"""LangGraph pipeline for a compact natural-language-to-SQL data agent."""

from __future__ import annotations

import json
import os
import re
from typing import Any, TypedDict

import pandas as pd

from config import (
    DOMAINS,
    REWRITE_SYSTEM_PROMPT,
    ROUTER_SYSTEM_PROMPT,
    SQL_SYSTEM_PROMPT,
    SUMMARY_SYSTEM_PROMPT,
)
from dataset import load_sample_database, run_query
from sql_safety import SQLSafetyError, ensure_safe_sql
from visualization import suggest_chart

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - project dependency covers normal use.
    load_dotenv = None

try:
    from langchain_openai import ChatOpenAI
except ImportError:  # pragma: no cover - lets tests run before dependencies are installed.
    ChatOpenAI = None

try:
    from langgraph.graph import END, StateGraph
except ImportError:  # pragma: no cover
    END = "__end__"
    StateGraph = None


class AgentState(TypedDict, total=False):
    question: str
    history: list[dict[str, str]]
    standalone_question: str
    domain: str
    sql: str
    rows: list[dict[str, Any]]
    columns: list[str]
    row_count: int
    summary: str
    chart: dict[str, Any]
    error: str


def create_llm() -> Any | None:
    """Create the Nebius OpenAI-compatible chat model when credentials exist."""

    if load_dotenv:
        load_dotenv()

    api_key = os.getenv("NEBIUS_API_KEY")
    if not api_key or ChatOpenAI is None:
        return None

    model = os.getenv("NEBIUS_MODEL", "Qwen/Qwen3-30B-A3B")
    base_url = os.getenv("NEBIUS_BASE_URL", "https://api.tokenfactory.nebius.com/v1/")

    try:
        return ChatOpenAI(model=model, api_key=api_key, base_url=base_url, temperature=0)
    except TypeError:
        return ChatOpenAI(
            model=model,
            openai_api_key=api_key,
            openai_api_base=base_url,
            temperature=0,
        )


def build_graph(conn: Any | None = None):
    """Build the LangGraph pipeline. Falls back to sequential execution if unavailable."""

    database = conn or load_sample_database()
    llm = create_llm()

    def rewrite_question(state: AgentState) -> AgentState:
        question = state["question"]
        history = state.get("history", [])
        if not llm or not history:
            return {"standalone_question": _fallback_rewrite(question, history)}

        history_text = "\n".join(
            f"{turn.get('role', 'user')}: {turn.get('content', '')}" for turn in history[-6:]
        )
        prompt = f"Conversation history:\n{history_text}\n\nLatest question:\n{question}"
        return {"standalone_question": _invoke_text(llm, REWRITE_SYSTEM_PROMPT, prompt)}

    def route_domain(state: AgentState) -> AgentState:
        question = state["standalone_question"]
        if not llm:
            return {"domain": _fallback_route(question)}

        response = _invoke_text(
            llm,
            ROUTER_SYSTEM_PROMPT,
            _domain_routing_prompt(question),
        ).lower()
        domain = "support" if "support" in response else "sales"
        return {"domain": domain}

    def generate_sql(state: AgentState) -> AgentState:
        question = state["standalone_question"]
        domain_name = state["domain"]

        if not llm:
            return {"sql": _fallback_sql(question, domain_name)}

        domain = DOMAINS[domain_name]
        prompt = f"""
Question:
{question}

Selected domain:
{domain.name} - {domain.description}

Allowed schema:
{domain.schema}
""".strip()
        generated = _extract_sql(_invoke_text(llm, SQL_SYSTEM_PROMPT, prompt))
        return {"sql": generated}

    def validate(state: AgentState) -> AgentState:
        domain = state["domain"]
        try:
            return {"sql": ensure_safe_sql(state["sql"], domain)}
        except SQLSafetyError:
            fallback = _fallback_sql(state["standalone_question"], domain)
            return {"sql": ensure_safe_sql(fallback, domain)}

    def execute(state: AgentState) -> AgentState:
        frame = run_query(database, state["sql"])
        return _frame_to_state(frame)

    def summarize(state: AgentState) -> AgentState:
        frame = pd.DataFrame(state.get("rows", []), columns=state.get("columns", []))
        if not llm:
            return {"summary": _fallback_summary(frame, state["standalone_question"])}

        sample_rows = json.dumps(state.get("rows", [])[:12], default=str, indent=2)
        prompt = f"""
Question: {state["standalone_question"]}
SQL: {state["sql"]}
Rows:
{sample_rows}
""".strip()
        return {"summary": _invoke_text(llm, SUMMARY_SYSTEM_PROMPT, prompt)}

    def recommend_chart(state: AgentState) -> AgentState:
        frame = pd.DataFrame(state.get("rows", []), columns=state.get("columns", []))
        return {"chart": suggest_chart(frame, state["standalone_question"])}

    if StateGraph is None:
        return _SequentialGraph(
            [rewrite_question, route_domain, generate_sql, validate, execute, summarize, recommend_chart]
        )

    graph = StateGraph(AgentState)
    graph.add_node("rewrite_question", rewrite_question)
    graph.add_node("route_domain", route_domain)
    graph.add_node("generate_sql", generate_sql)
    graph.add_node("validate", validate)
    graph.add_node("execute", execute)
    graph.add_node("summarize", summarize)
    graph.add_node("recommend_chart", recommend_chart)

    graph.set_entry_point("rewrite_question")
    graph.add_edge("rewrite_question", "route_domain")
    graph.add_edge("route_domain", "generate_sql")
    graph.add_edge("generate_sql", "validate")
    graph.add_edge("validate", "execute")
    graph.add_edge("execute", "summarize")
    graph.add_edge("summarize", "recommend_chart")
    graph.add_edge("recommend_chart", END)

    return graph.compile()


def answer_question(
    question: str,
    history: list[dict[str, str]] | None = None,
    conn: Any | None = None,
) -> AgentState:
    """Run the complete data-agent pipeline for one question."""

    app = build_graph(conn)
    return app.invoke({"question": question, "history": history or []})


def _invoke_text(llm: Any, system_prompt: str, user_prompt: str) -> str:
    response = llm.invoke(
        [
            ("system", system_prompt),
            ("human", user_prompt),
        ]
    )
    return str(getattr(response, "content", response)).strip()


def _domain_routing_prompt(question: str) -> str:
    descriptions = "\n".join(
        f"- {domain.name}: {domain.description}" for domain in DOMAINS.values()
    )
    return f"{descriptions}\n\nQuestion: {question}"


def _extract_sql(text: str) -> str:
    fenced = re.search(r"```(?:sql)?\s*(.*?)```", text, re.IGNORECASE | re.DOTALL)
    if fenced:
        return fenced.group(1).strip()
    return text.strip()


def _frame_to_state(frame: pd.DataFrame) -> AgentState:
    safe_frame = frame.where(pd.notnull(frame), None)
    return {
        "rows": safe_frame.to_dict(orient="records"),
        "columns": list(safe_frame.columns),
        "row_count": len(safe_frame),
    }


def _fallback_rewrite(question: str, history: list[dict[str, str]]) -> str:
    if history and question.lower().strip().startswith(("and ", "what about", "show those")):
        previous = next(
            (turn["content"] for turn in reversed(history) if turn.get("role") == "user"),
            "",
        )
        return f"{previous}. Follow-up: {question}"
    return question


def _fallback_route(question: str) -> str:
    support_terms = {
        "ticket",
        "tickets",
        "support",
        "priority",
        "resolution",
        "urgent",
        "status",
        "satisfaction",
    }
    question_terms = set(re.findall(r"[a-zA-Z]+", question.lower()))
    return "support" if question_terms.intersection(support_terms) else "sales"


def _fallback_sql(question: str, domain_name: str) -> str:
    lowered = question.lower()

    if domain_name == "support":
        if "priority" in lowered and ("open" in lowered or "unresolved" in lowered):
            return """
            SELECT priority, COUNT(*) AS open_ticket_count
            FROM support_tickets
            WHERE status != 'Closed'
            GROUP BY priority
            ORDER BY open_ticket_count DESC
            """
        if "resolution" in lowered or "average" in lowered:
            return """
            SELECT category, ROUND(AVG(resolution_hours), 1) AS avg_resolution_hours
            FROM support_tickets
            WHERE resolution_hours IS NOT NULL
            GROUP BY category
            ORDER BY avg_resolution_hours DESC
            LIMIT 25
            """
        if "segment" in lowered and "urgent" in lowered:
            return """
            SELECT c.segment, COUNT(*) AS urgent_ticket_count
            FROM support_tickets AS t
            JOIN customers AS c ON c.customer_id = t.customer_id
            WHERE t.priority = 'Urgent'
            GROUP BY c.segment
            ORDER BY urgent_ticket_count DESC
            LIMIT 25
            """
        return """
        SELECT status, COUNT(*) AS ticket_count
        FROM support_tickets
        GROUP BY status
        ORDER BY ticket_count DESC
        """

    if "reorder" in lowered or "inventory" in lowered or "stock" in lowered:
        return """
        SELECT product_name, category, stock_quantity, reorder_level
        FROM products
        WHERE stock_quantity <= reorder_level
        ORDER BY stock_quantity ASC, product_name
        """
    if "product" in lowered:
        return """
        SELECT p.product_name, ROUND(SUM(o.quantity * o.unit_price * (1 - o.discount_pct)), 2) AS revenue
        FROM orders AS o
        JOIN products AS p ON p.product_id = o.product_id
        GROUP BY p.product_name
        ORDER BY revenue DESC
        LIMIT 10
        """
    if "month" in lowered or "monthly" in lowered or "channel" in lowered:
        return """
        SELECT strftime('%Y-%m', order_date) AS month, channel,
               ROUND(SUM(quantity * unit_price * (1 - discount_pct)), 2) AS revenue
        FROM orders
        GROUP BY month, channel
        ORDER BY month, channel
        """
    return """
    SELECT c.region, ROUND(SUM(o.quantity * o.unit_price * (1 - o.discount_pct)), 2) AS revenue
    FROM orders AS o
    JOIN customers AS c ON c.customer_id = o.customer_id
    GROUP BY c.region
    ORDER BY revenue DESC
    LIMIT 25
    """


def _fallback_summary(frame: pd.DataFrame, question: str) -> str:
    if frame.empty:
        return "The query ran successfully, but it did not return any rows."

    top_row = frame.iloc[0].to_dict()
    readable = ", ".join(f"{key}: {value}" for key, value in top_row.items())
    return (
        f"The query returned {len(frame)} row(s) for: {question}. "
        f"The top result is {readable}."
    )


class _SequentialGraph:
    """Tiny invoke-compatible fallback used when LangGraph is not installed yet."""

    def __init__(self, nodes: list[Any]) -> None:
        self.nodes = nodes

    def invoke(self, state: AgentState) -> AgentState:
        current = dict(state)
        for node in self.nodes:
            current.update(node(current))
        return current

