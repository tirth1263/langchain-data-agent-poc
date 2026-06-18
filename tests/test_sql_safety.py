from sql_safety import validate_sql


def test_allows_sales_select_for_domain_tables():
    result = validate_sql(
        """
        SELECT c.region, SUM(o.quantity * o.unit_price) AS revenue
        FROM orders AS o
        JOIN customers AS c ON c.customer_id = o.customer_id
        GROUP BY c.region
        """,
        "sales",
    )

    assert result.ok
    assert set(result.tables) == {"customers", "orders"}


def test_blocks_write_keywords():
    result = validate_sql("DELETE FROM orders", "sales")

    assert not result.ok
    assert "Only SELECT" in result.reason or "Blocked" in result.reason


def test_blocks_cross_domain_tables():
    result = validate_sql("SELECT * FROM support_tickets", "sales")

    assert not result.ok
    assert "outside sales" in result.reason


def test_blocks_multiple_statements_and_comments():
    multi = validate_sql("SELECT * FROM orders; SELECT * FROM customers", "sales")
    comment = validate_sql("SELECT * FROM orders -- sneaky", "sales")

    assert not multi.ok
    assert not comment.ok

