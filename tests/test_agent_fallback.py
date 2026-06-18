from agent import answer_question
from dataset import load_sample_database


def test_agent_fallback_answers_sales_question(monkeypatch):
    monkeypatch.delenv("NEBIUS_API_KEY", raising=False)
    conn = load_sample_database()

    result = answer_question("What is revenue by region?", conn=conn)

    assert result["domain"] == "sales"
    assert "SELECT" in result["sql"].upper()
    assert result["row_count"] > 0
    assert result["chart"]["type"] in {"bar", "line", "table"}


def test_agent_fallback_answers_support_question(monkeypatch):
    monkeypatch.delenv("NEBIUS_API_KEY", raising=False)
    conn = load_sample_database()

    result = answer_question("How many open support tickets are there by priority?", conn=conn)

    assert result["domain"] == "support"
    assert "support_tickets" in result["sql"]
    assert result["row_count"] > 0

