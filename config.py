"""Domain configuration and reusable prompts for the data agent."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DomainConfig:
    """A specialized data domain the router can select."""

    name: str
    description: str
    allowed_tables: tuple[str, ...]
    schema: str
    sample_questions: tuple[str, ...]


DOMAINS: dict[str, DomainConfig] = {
    "sales": DomainConfig(
        name="sales",
        description="Orders, products, customers, revenue, inventory, channels, and regions.",
        allowed_tables=("orders", "products", "customers"),
        schema="""
orders(
  order_id INTEGER PRIMARY KEY,
  order_date TEXT,
  customer_id INTEGER,
  product_id INTEGER,
  channel TEXT,
  quantity INTEGER,
  unit_price REAL,
  discount_pct REAL,
  FOREIGN KEY(customer_id) REFERENCES customers(customer_id),
  FOREIGN KEY(product_id) REFERENCES products(product_id)
)

products(
  product_id INTEGER PRIMARY KEY,
  product_name TEXT,
  category TEXT,
  reorder_level INTEGER,
  stock_quantity INTEGER,
  unit_cost REAL
)

customers(
  customer_id INTEGER PRIMARY KEY,
  customer_name TEXT,
  segment TEXT,
  region TEXT
)
""".strip(),
        sample_questions=(
            "What is revenue by region?",
            "Which products generated the most revenue?",
            "Show monthly revenue by channel.",
            "Which products are below reorder level?",
        ),
    ),
    "support": DomainConfig(
        name="support",
        description="Support tickets, priorities, statuses, categories, customer segments, and resolution time.",
        allowed_tables=("support_tickets", "customers"),
        schema="""
support_tickets(
  ticket_id INTEGER PRIMARY KEY,
  created_date TEXT,
  customer_id INTEGER,
  category TEXT,
  priority TEXT,
  status TEXT,
  resolution_hours REAL,
  satisfaction_score REAL,
  FOREIGN KEY(customer_id) REFERENCES customers(customer_id)
)

customers(
  customer_id INTEGER PRIMARY KEY,
  customer_name TEXT,
  segment TEXT,
  region TEXT
)
""".strip(),
        sample_questions=(
            "How many open support tickets are there by priority?",
            "What is the average resolution time by ticket category?",
            "Which customer segments have the most urgent tickets?",
            "Show support tickets by status.",
        ),
    ),
}


ROUTER_SYSTEM_PROMPT = """
You are a strict data-domain router for a natural-language-to-SQL assistant.
Choose exactly one domain: sales or support.
Return only the domain name.
""".strip()


REWRITE_SYSTEM_PROMPT = """
Rewrite the user question into a standalone analytics question.
Preserve all measurable intent and relevant references from the conversation history.
Return only the rewritten question.
""".strip()


SQL_SYSTEM_PROMPT = """
You write SQLite SELECT queries for a controlled analytics demo.
Rules:
- Return exactly one SQL query and nothing else.
- Use only the provided schema.
- Use SQLite syntax.
- Query must be read-only.
- Prefer explicit column aliases for aggregated metrics.
- Add LIMIT 25 unless the question asks for a complete list.
""".strip()


SUMMARY_SYSTEM_PROMPT = """
Summarize SQL query results for a business audience in two concise sentences.
Mention the biggest pattern or the top row if one is obvious.
Do not invent values that are not present in the result.
""".strip()

