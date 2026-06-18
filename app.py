"""Streamlit interface for the LangChain Data Agent PoC."""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from agent import answer_question
from config import DOMAINS
from dataset import database_preview, load_sample_database


load_dotenv()


@st.cache_resource
def get_connection():
    return load_sample_database()


def main() -> None:
    st.set_page_config(
        page_title="LangChain Data Agent PoC",
        page_icon=":bar_chart:",
        layout="wide",
    )

    conn = get_connection()
    st.title("LangChain Data Agent PoC")
    st.caption("Ask plain-English questions, inspect safe SQL, and explore sample results.")

    with st.sidebar:
        st.header("Sample questions")
        selected_question = None
        for domain in DOMAINS.values():
            st.subheader(domain.name.title())
            for question in domain.sample_questions:
                if st.button(question, key=f"{domain.name}-{question}", use_container_width=True):
                    selected_question = question

        st.divider()
        st.subheader("Loaded data")
        st.json(database_preview(conn))

        if st.button("Clear conversation", use_container_width=True):
            st.session_state.history = []
            st.rerun()

    if "history" not in st.session_state:
        st.session_state.history = []

    question = st.chat_input("Ask about sales or support data")
    if selected_question:
        question = selected_question

    for turn in st.session_state.history:
        with st.chat_message(turn["role"]):
            st.markdown(turn["content"])

    if question:
        st.session_state.history.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            with st.spinner("Routing, generating SQL, validating, and querying..."):
                result = answer_question(question, st.session_state.history[:-1], conn)
            _render_result(result)

        st.session_state.history.append(
            {"role": "assistant", "content": result.get("summary", "Query complete.")}
        )


def _render_result(result: dict) -> None:
    st.success(result.get("summary", "Query complete."))

    meta_cols = st.columns(3)
    meta_cols[0].metric("Domain", result.get("domain", "unknown").title())
    meta_cols[1].metric("Rows", result.get("row_count", 0))
    meta_cols[2].metric("Chart", result.get("chart", {}).get("type", "table").title())

    st.code(result.get("sql", ""), language="sql")

    frame = pd.DataFrame(result.get("rows", []), columns=result.get("columns", []))
    if frame.empty:
        st.info("No rows returned.")
        return

    table_tab, chart_tab = st.tabs(["Results", "Chart"])
    with table_tab:
        st.dataframe(frame, use_container_width=True, hide_index=True)

    with chart_tab:
        _render_chart(frame, result.get("chart", {}))


def _render_chart(frame: pd.DataFrame, chart: dict) -> None:
    chart_type = chart.get("type", "table")
    x = chart.get("x")
    y = chart.get("y")

    if chart_type not in {"bar", "line"} or not x or not y or x not in frame or y not in frame:
        st.dataframe(frame, use_container_width=True, hide_index=True)
        return

    if chart_type == "line":
        spec = alt.Chart(frame).mark_line(point=True).encode(
            x=alt.X(x, sort=None),
            y=alt.Y(y),
            color=alt.Color("channel:N") if "channel" in frame.columns and x != "channel" else alt.value("#2563eb"),
            tooltip=list(frame.columns),
        )
    else:
        spec = alt.Chart(frame).mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
            x=alt.X(x, sort="-y"),
            y=alt.Y(y),
            tooltip=list(frame.columns),
            color=alt.Color(x, legend=None),
        )

    st.altair_chart(spec.properties(title=chart.get("title", "Suggested chart")), use_container_width=True)


if __name__ == "__main__":
    main()
