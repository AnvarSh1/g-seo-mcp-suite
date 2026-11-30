---
name: seo-analysis
description: Run SEO analysis using Google Search Console, GA4, and content quality checks via g-mcp tools
user_invocable: true
---

# SEO Analysis Skill

Use g-mcp MCP server tools for search performance analysis, site analytics, and content quality.

## Available tools

### Data retrieval
- `list_sites` — show all Search Console properties
- `search_performance` — clicks, impressions, CTR, position by query/page/date
- `analytics_report` — custom GA4 report
- `traffic_overview` — daily traffic summary from GA4
- `top_pages` — highest-traffic pages from GA4
- `traffic_sources` — channel breakdown from GA4

### Indexing & sitemaps
- `sitemap_status` — submitted sitemaps with errors, warnings, content breakdown
- `inspect_url` — URL Inspection API: indexing state, crawl info, canonicals, mobile usability
- `coverage_audit` — bulk-inspect all sitemap URLs, grouped by coverage state

### Analysis
- `declining_pages` — pages losing clicks/impressions over time
- `keyword_opportunities` — high-impression queries with weak ranking (position 5-20)
- `detect_anomalies` — traffic spikes and drops (z-score based)
- `search_analytics_crossref` — combine Search Console + GA4 per page

### Content quality
- `content_quality_check` — validates SEO title (max 60 chars), meta description (120-155 chars), heading hierarchy, AI clichés, affiliate link compliance
- `duplicate_content_check` — finds n-gram overlaps across pages

## Workflows

### Full SEO audit
1. `list_sites` if no site URL provided
2. `keyword_opportunities` — find quick wins (position 5-20 with high impressions)
3. `declining_pages` — flag content needing attention (use 90-day range for trends)
4. `search_analytics_crossref` — correlate search visibility with on-site engagement
5. `detect_anomalies` — flag unusual traffic patterns
6. Summarize with actionable recommendations and charts

### Keyword research assist
- Pull `search_performance` with dimensions ["query"] for existing ranking data
- Group queries sharing 3+ top-10 URLs — they belong on one page
- Position 5-20 with high impressions = best opportunities
- Flag queries where site ranks but has no dedicated page

### Content quality audit
- Run `content_quality_check` on each page
- Flag: titles over 60 chars, missing meta descriptions, skipped heading levels
- Check for AI clichés (em dashes, "Discover the...", "In today's...", "seamless", etc.)
- Verify affiliate link rel attributes (sponsored, nofollow, noopener)
- Run `duplicate_content_check` across all pages in a cluster

### Performance monitoring
- Compare 28-day windows (this period vs previous)
- Use 90-day ranges for trend analysis
- Watch for pages dropping from page 1 to page 2 (position 10-11 boundary)
- High impressions but low sessions = CTR problem
- Good rankings but high bounce rate = content quality problem

## SEO principles (from real audits)

### What works
- Quality over volume: 20 strong pages beat 200 thin ones
- One page per search intent — if two queries share 3+ SERP results, combine them
- Hub-and-spoke structure: category hub links to all articles, articles link back
- Descriptive anchor text (never "read more" or "click here")
- At least 3-5 internal links per article body

### What fails
- Thin overlapping posts hurt the whole cluster
- Pages with only affiliate links and no original analysis
- Title tags missing the actual search phrase (high impressions, zero clicks)
- Title tags over 77 chars starting with wrong keyword
- Dropping ranked phrases from H2s during rewrites (ranking drops)
- JavaScript "load more" hiding pages from crawlers

### Timing
- Judge SEO changes after 2-6 weeks minimum
- Change one thing at a time to isolate impact
- New pages typically index within ~1 week
