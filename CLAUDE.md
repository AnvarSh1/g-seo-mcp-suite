# g-mcp

MCP server for Google Search Console + Google Analytics 4 aggregation and analysis.

## Setup

1. Create OAuth credentials at Google Cloud Console (APIs & Services > Credentials > OAuth 2.0 Client ID, type "Desktop app")
2. Enable "Search Console API" and "Google Analytics Data API" in the GCP project
3. Download credentials JSON to `~/.config/g-mcp/credentials.json`
4. Run the server — first run will open browser for OAuth consent

## Running

```bash
uv run g-mcp
```

## MCP config (for Claude Code)

Add to `~/.claude/settings.json` or project `.claude/settings.json`:

```json
{
  "mcpServers": {
    "g-mcp": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/g-mcp", "g-mcp"]
    }
  }
}
```

## Project structure

- `src/g_mcp/server.py` — MCP server with all tool definitions
- `src/g_mcp/auth.py` — OAuth2 flow
- `src/g_mcp/search_console.py` — Search Console API wrapper
- `src/g_mcp/analytics.py` — GA4 API wrapper
- `src/g_mcp/analysis.py` — Pandas-based analysis (trends, anomalies, opportunities)
- `src/g_mcp/content_checks.py` — SEO and content quality validation
