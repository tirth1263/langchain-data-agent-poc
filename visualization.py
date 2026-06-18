"""Small chart suggestion helpers for tabular SQL results."""

from __future__ import annotations

from typing import Any

import pandas as pd


def suggest_chart(frame: pd.DataFrame, question: str = "") -> dict[str, Any]:
    """Return a simple chart recommendation based on columns and question text."""

    if frame.empty or len(frame.columns) < 2:
        return {"type": "table", "title": "Table view"}

    lowered = question.lower()
    numeric_columns = [
        column for column in frame.columns if pd.api.types.is_numeric_dtype(frame[column])
    ]
    text_columns = [
        column
        for column in frame.columns
        if column not in numeric_columns and not pd.api.types.is_datetime64_any_dtype(frame[column])
    ]

    time_candidates = [
        column
        for column in frame.columns
        if "date" in column.lower() or "month" in column.lower() or "week" in column.lower()
    ]

    if numeric_columns and time_candidates:
        return {
            "type": "line",
            "x": time_candidates[0],
            "y": numeric_columns[0],
            "title": f"{numeric_columns[0].replace('_', ' ').title()} over time",
        }

    if "status" in lowered or "priority" in lowered or "category" in lowered:
        if numeric_columns and text_columns:
            return {
                "type": "bar",
                "x": text_columns[0],
                "y": numeric_columns[0],
                "title": f"{numeric_columns[0].replace('_', ' ').title()} by {text_columns[0]}",
            }

    if numeric_columns and text_columns:
        return {
            "type": "bar",
            "x": text_columns[0],
            "y": numeric_columns[0],
            "title": f"{numeric_columns[0].replace('_', ' ').title()} by {text_columns[0]}",
        }

    return {"type": "table", "title": "Table view"}

