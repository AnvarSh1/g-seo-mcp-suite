# g-mcp

MCP server that connects Google Search Console and Google Analytics 4 to Claude Code. Pull search performance data, run traffic analysis, detect keyword opportunities, and audit content quality — all from your AI assistant.

## Tools

**15 tools** across four categories:

### Data retrieval
| Tool | Description |
|------|-------------|
| `list_sites` | List all Search Console properties |
| `search_performance` | Clicks, impressions, CTR, position by query/page/date |
| `analytics_report` | Custom GA4 report with any metrics and dimensions |
| `traffic_overview` | Daily sessions, users, bounce rate, page views |
| `top_pages` | Highest-traffic pages from GA4 |
| `traffic_sources` | Channel breakdown (organic, direct, social, etc.) |

### Indexing & sitemaps
| Tool | Description |
|------|-------------|
| `sitemap_status` | List submitted sitemaps with errors, warnings, and content breakdown |
| `inspect_url` | URL Inspection API: indexing state, crawl info, canonicals, mobile usability |
| `coverage_audit` | Bulk-inspect all sitemap URLs, grouped by coverage state |

### Analysis
| Tool | Description |
|------|-------------|
| `declining_pages` | Pages losing clicks/impressions (half-over-half comparison) |
| `keyword_opportunities` | High impressions + weak ranking = quick wins |
| `detect_anomalies` | Z-score based traffic spike and drop detection |
| `search_analytics_crossref` | Join Search Console + GA4 data per page |

### Content quality
| Tool | Description |
|------|-------------|
| `content_quality_check` | SEO title, meta description, heading hierarchy, AI clichés, affiliate link compliance |
| `duplicate_content_check` | N-gram overlap detection across pages |

## Setup

### 1. Google Cloud credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a project (or use an existing one)
3. Enable **Search Console API** and **Google Analytics Data API**
4. Go to **APIs & Services > Credentials**
5. Create an **OAuth 2.0 Client ID** (type: Desktop app)
6. Download the JSON and save it:

```bash
mkdir -p ~/.config/g-mcp
mv ~/Downloads/client_secret_*.json ~/.config/g-mcp/credentials.json
```

### 2. Configure Claude Code

Add to your Claude Code MCP settings:

**From git (private repo):**
```json
{
  "mcpServers": {
    "g-mcp": {
      "command": "uvx",
      "args": ["--from", "git+ssh://git@github.com/OWNER/g-mcp.git", "g-mcp"]
    }
  }
}
```

**Local development:**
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

### 3. Authenticate

On first run, your browser opens for Google OAuth consent. The token is saved to `~/.config/g-mcp/token.json` and refreshes automatically.

## Configuration

All configuration is via environment variables. No credentials are stored in or expected within the project directory.

| Variable | Default | Description |
|----------|---------|-------------|
| `G_MCP_CREDENTIALS` | `~/.config/g-mcp/credentials.json` | Path to OAuth credentials file |
| `G_MCP_TOKEN` | `~/.config/g-mcp/token.json` | Path to saved auth token |

## Usage examples

Once configured, the tools are available in Claude Code:

- "Show me my Search Console sites"
- "What are my top keyword opportunities for example.com?"
- "Find pages with declining traffic over the last 90 days"
- "Cross-reference search performance with analytics for my site"
- "Check this page's HTML for SEO issues"
- "Detect any traffic anomalies this month"

### Skill

The included `/seo-analysis` skill provides guided workflows for full SEO audits, keyword research, and content quality checks.

## Development

```bash
git clone <repo-url>
cd g-mcp
uv sync
uv run g-mcp
```

## Project structure

```
src/g_mcp/
├── server.py          # MCP server, tool definitions
├── auth.py            # Google OAuth2 flow
├── search_console.py  # Search Console API wrapper
├── analytics.py       # GA4 Data API wrapper
├── analysis.py        # Pandas-based analysis (trends, anomalies, opportunities)
└── content_checks.py  # SEO and content quality validation
```

## Security

- Credentials are stored in `~/.config/g-mcp/`, never in the project directory
- OAuth scopes are read-only (`webmasters.readonly`, `analytics.readonly`)
- No data leaves your machine — the MCP server runs locally
- `.gitignore` excludes credential files, tokens, and env files

## License

MIT
