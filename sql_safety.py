"""Read-only SQL guard for the demo agent."""

from __future__ import annotations

import re
from dataclasses import dataclass

from config import DOMAINS


COMMENT_PATTERNS = ("--", "/*", "*/", "#")
WRITE_KEYWORDS = {
    "alter",
    "analyze",
    "attach",
    "create",
    "delete",
    "detach",
    "drop",
    "insert",
    "pragma",
    "reindex",
    "replace",
    "truncate",
    "update",
    "vacuum",
}
TABLE_REF_RE = re.compile(r"\b(?:from|join)\s+([a-zA-Z_][a-zA-Z0-9_]*)", re.IGNORECASE)
CTE_RE = re.compile(r"\bwith\s+([a-zA-Z_][a-zA-Z0-9_]*)\s+as\s*\(", re.IGNORECASE)
WORD_RE = re.compile(r"\b[a-zA-Z_][a-zA-Z0-9_]*\b")


class SQLSafetyError(ValueError):
    """Raised when generated SQL fails the read-only guard."""


@dataclass(frozen=True)
class SQLValidationResult:
    ok: bool
    sql: str
    reason: str = ""
    tables: tuple[str, ...] = ()


def normalize_sql(sql: str) -> str:
    """Trim whitespace and remove a single trailing semicolon."""

    cleaned = sql.strip()
    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].strip()
    return cleaned


def validate_sql(sql: str, domain_name: str) -> SQLValidationResult:
    """Validate that SQL is read-only and scoped to the selected domain."""

    if domain_name not in DOMAINS:
        return SQLValidationResult(False, sql, f"Unknown domain: {domain_name}")

    cleaned = normalize_sql(sql)
    lowered = cleaned.lower()

    if not cleaned:
        return SQLValidationResult(False, cleaned, "SQL is empty.")

    if any(pattern in cleaned for pattern in COMMENT_PATTERNS):
        return SQLValidationResult(False, cleaned, "SQL comments are not allowed.")

    if ";" in cleaned:
        return SQLValidationResult(False, cleaned, "Multiple SQL statements are not allowed.")

    first_word = WORD_RE.search(lowered)
    if not first_word or first_word.group(0) not in {"select", "with"}:
        return SQLValidationResult(False, cleaned, "Only SELECT queries are allowed.")

    words = set(WORD_RE.findall(lowered))
    blocked = sorted(words.intersection(WRITE_KEYWORDS))
    if blocked:
        return SQLValidationResult(False, cleaned, f"Blocked keyword(s): {', '.join(blocked)}.")

    cte_names = {match.group(1).lower() for match in CTE_RE.finditer(lowered)}
    referenced_tables = {
        match.group(1).lower()
        for match in TABLE_REF_RE.finditer(cleaned)
        if match.group(1).lower() not in cte_names
    }

    if not referenced_tables:
        return SQLValidationResult(False, cleaned, "Query must read from at least one table.")

    disallowed_system_tables = sorted(
        table for table in referenced_tables if table.startswith("sqlite_")
    )
    if disallowed_system_tables:
        return SQLValidationResult(
            False,
            cleaned,
            f"SQLite system table(s) are not allowed: {', '.join(disallowed_system_tables)}.",
        )

    allowed_tables = set(DOMAINS[domain_name].allowed_tables)
    disallowed_tables = sorted(referenced_tables - allowed_tables)
    if disallowed_tables:
        return SQLValidationResult(
            False,
            cleaned,
            f"Table(s) outside {domain_name} domain: {', '.join(disallowed_tables)}.",
        )

    return SQLValidationResult(True, cleaned, tables=tuple(sorted(referenced_tables)))


def ensure_safe_sql(sql: str, domain_name: str) -> str:
    """Return normalized SQL or raise SQLSafetyError."""

    result = validate_sql(sql, domain_name)
    if not result.ok:
        raise SQLSafetyError(result.reason)
    return result.sql

