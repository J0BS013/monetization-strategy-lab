.PHONY: setup test lint preflight app
setup:
	uv sync --frozen
test:
	uv run pytest -q
lint:
	uv run ruff check .
preflight:
	uv run python -m monetization.cli preflight
app:
	uv run streamlit run app/Home.py --server.address 127.0.0.1
