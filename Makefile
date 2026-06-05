.PHONY: install dev test lint format run run-stdio run-http clean

# Use uv if available, fall back to plain python+pip
UV ?= uv
PY ?= python3

install:
	$(UV) sync --extra dev

dev:
	$(UV) sync --extra dev

test:
	$(UV) run pytest -q

lint:
	$(UV) run ruff check src tests

format:
	$(UV) run ruff format src tests

# Default MCP transport — stdio (works with Vibe-Trading, Claude Desktop, Cursor, OpenClaw).
run:
	$(UV) run python -m moex_mcp.server.mcp_server

# Explicit stdio (default)
run-stdio:
	$(UV) run python -m moex_mcp.server.mcp_server --transport stdio

# HTTP transport for curl testing / web MCP clients
run-http:
	$(UV) run python -m moex_mcp.server.mcp_server --transport http --port 8002

clean:
	rm -rf build dist src/*.egg-info .pytest_cache .ruff_cache
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
