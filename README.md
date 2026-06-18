# LangChain Data Agent PoC

A compact natural-language-to-SQL data agent that turns business questions into safe SQLite queries, executes them on local sample data, and returns a concise result summary with a chart suggestion.

This project is inspired by the useful shape of `eosho/langchain_data_agent`, but it is implemented from scratch as a small cookbook-style proof of concept. It is intentionally lightweight: easy to read, easy to run, and focused on the core agent workflow rather than full data-platform complexity.

![LangChain Data Agent PoC preview](public/project-preview.png)

## Why this project is interesting

Natural-language analytics demos often skip the hard parts: follow-up questions, domain routing, schema scoping, SQL validation, and readable results. This PoC keeps those pieces visible in a small codebase:

- Rewrites follow-up questions into standalone analytics questions.
- Routes each question to a specialized data domain.
- Generates SQL for only the selected domain schema.
- Validates that generated SQL is read-only and scoped to approved tables.
- Executes against CSV-backed sample data loaded into in-memory SQLite.
- Summarizes results and suggests a simple chart.
- Runs from both a Streamlit UI and a terminal CLI.

The LLM integration uses Nebius Token Factory through LangChain's OpenAI-compatible client. If `NEBIUS_API_KEY` is not set, the app uses deterministic fallback SQL for the bundled sample questions so reviewers can still explore the project immediately.

## Included data domains

### Sales

Tables: `orders`, `products`, `customers`

Useful for questions about:

- Revenue by region, product, month, and channel
- Product performance
- Inventory and reorder levels
- Customer segments and regions

### Support

Tables: `support_tickets`, `customers`

Useful for questions about:

- Open tickets by priority
- Ticket status distribution
- Average resolution time
- Urgent issues by customer segment

## Architecture

```mermaid
flowchart LR
    A["User question"] --> B["Rewrite follow-up"]
    B --> C["Route domain"]
    C --> D["Generate SQL"]
    D --> E["Read-only SQL guard"]
    E --> F["SQLite execution"]
    F --> G["Summarize result"]
    G --> H["Suggest chart"]
```

## Project structure

```text
langchain-data-agent-poc/
|-- agent.py             # LangGraph pipeline and Nebius LLM calls
|-- app.py               # Streamlit UI
|-- config.py            # Domain definitions and prompt templates
|-- dataset.py           # CSV to in-memory SQLite loader
|-- main.py              # CLI entry point
|-- sql_safety.py        # Read-only SQL validation
|-- visualization.py     # Simple chart suggestion logic
|-- data/
|   |-- customers.csv
|   |-- orders.csv
|   |-- products.csv
|   `-- support_tickets.csv
|-- tests/
|   |-- test_agent_fallback.py
|   `-- test_sql_safety.py
|-- docs/                # Published GitHub Pages website
|-- public/              # README preview image
|-- env.example
|-- pyproject.toml
`-- README.md
```

## Setup

```bash
git clone https://github.com/tirth1263/langchain-data-agent-poc.git
cd langchain-data-agent-poc
python -m venv .venv
source .venv/bin/activate
pip install -e .
cp env.example .env
```

On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
Copy-Item env.example .env
```

Edit `.env` and add your Nebius key:

```bash
NEBIUS_API_KEY=your-nebius-token-factory-key
NEBIUS_MODEL=Qwen/Qwen3-30B-A3B
NEBIUS_BASE_URL=https://api.tokenfactory.nebius.com/v1/
```

## Run the Streamlit UI

```bash
streamlit run app.py
```

## Run the CLI

Interactive mode:

```bash
python main.py
```

Single question:

```bash
python main.py "What is revenue by region?"
```

## Sample questions

Sales:

- What is revenue by region?
- Which products generated the most revenue?
- Show monthly revenue by channel.
- Which products are below reorder level?

Support:

- How many open support tickets are there by priority?
- What is the average resolution time by ticket category?
- Which customer segments have the most urgent tickets?
- Show support tickets by status.

## SQL safety guard

`sql_safety.py` protects the local database demo by blocking:

- Writes such as `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, and `CREATE`
- Multiple statements
- SQL comments
- SQLite system tables
- Tables outside the selected domain
- Queries that do not start with `SELECT` or `WITH`

This keeps the agent's SQL generation behavior inspectable while still enforcing strict read-only boundaries.

## Published website

The repository includes a static GitHub Pages website in the `docs/` directory. It presents an interactive demo console with sample questions, generated SQL, result rows, and chart suggestions.

Live demo: https://tirth1263.github.io/langchain-data-agent-poc/

## Run tests

```bash
pip install -e ".[dev]"
pytest
```

## Notes for reviewers

- The project ships with deterministic fallback SQL so the core flow works without a live LLM key.
- Adding `NEBIUS_API_KEY` enables LangChain's OpenAI-compatible chat model path.
- The data is intentionally small and local so the SQL, tables, and chart outputs are easy to inspect.
- The code favors clarity over abstraction, making it a good starting point for more advanced NL-to-SQL experiments.
