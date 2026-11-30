"""MCP server for Google Search Console + Analytics."""

import json

from mcp.server.mcpserver import MCPServer

from .auth import get_credentials
from .search_console import SearchConsole
from .analytics import Analytics
from .analysis import (
    detect_declining_pages,
    find_keyword_opportunities,
    traffic_anomalies,
    cross_reference_search_analytics,
)
from .content_checks import run_all_checks, check_duplicate_phrases

mcp = MCPServer(
    "g-mcp",
    description="Google Search Console + Analytics aggregation and analysis",
)

_credentials = None
_search_console = None
_analytics = None


def _get_search_console() -> SearchConsole:
    global _credentials, _search_console
    if _search_console is None:
        _credentials = get_credentials()
        _search_console = SearchConsole(_credentials)
    return _search_console


def _get_analytics() -> Analytics:
    global _credentials, _analytics
    if _analytics is None:
        _credentials = get_credentials()
        _analytics = Analytics(_credentials)
    return _analytics


# --- Search Console tools ---


@mcp.tool()
def list_sites() -> str:
    """List all sites available in Google Search Console."""
    sc = _get_search_console()
    sites = sc.list_sites()
    return json.dumps(sites, indent=2)


@mcp.tool()
def search_performance(
    site_url: str,
    start_date: str | None = None,
    end_date: str | None = None,
    dimensions: list[str] | None = None,
    row_limit: int = 1000,
) -> str:
    """Query Google Search Console performance data.

    Args:
        site_url: The site URL (e.g., "https://example.com" or "sc-domain:example.com")
        start_date: Start date in YYYY-MM-DD format (default: 28 days ago)
        end_date: End date in YYYY-MM-DD format (default: yesterday)
        dimensions: List of dimensions: query, page, date, country, device (default: query, page, date)
        row_limit: Maximum rows to return (default: 1000)
    """
    sc = _get_search_console()
    df = sc.query_performance(
        site_url=site_url,
        start_date=start_date,
        end_date=end_date,
        dimensions=dimensions,
        row_limit=row_limit,
    )
    return df.to_json(orient="records", date_format="iso")


# --- Analytics tools ---


@mcp.tool()
def analytics_report(
    property_id: str,
    metrics: list[str],
    dimensions: list[str] | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    row_limit: int = 1000,
) -> str:
    """Run a custom Google Analytics 4 report.

    Args:
        property_id: GA4 property ID (numeric, e.g., "123456789")
        metrics: List of metrics (e.g., sessions, totalUsers, bounceRate, screenPageViews)
        dimensions: List of dimensions (e.g., date, pagePath, sessionDefaultChannelGroup)
        start_date: Start date YYYY-MM-DD (default: 28 days ago)
        end_date: End date YYYY-MM-DD (default: yesterday)
        row_limit: Maximum rows (default: 1000)
    """
    ga = _get_analytics()
    df = ga.run_report(
        property_id=property_id,
        metrics=metrics,
        dimensions=dimensions,
        start_date=start_date,
        end_date=end_date,
        row_limit=row_limit,
    )
    return df.to_json(orient="records", date_format="iso")


@mcp.tool()
def traffic_overview(
    property_id: str,
    start_date: str | None = None,
    end_date: str | None = None,
) -> str:
    """Get a traffic overview from GA4: sessions, users, bounce rate, page views by date.

    Args:
        property_id: GA4 property ID
        start_date: Start date YYYY-MM-DD (default: 28 days ago)
        end_date: End date YYYY-MM-DD (default: yesterday)
    """
    ga = _get_analytics()
    df = ga.get_traffic_overview(property_id, start_date, end_date)
    return df.to_json(orient="records", date_format="iso")


@mcp.tool()
def top_pages(
    property_id: str,
    start_date: str | None = None,
    end_date: str | None = None,
    row_limit: int = 50,
) -> str:
    """Get top pages from GA4 by sessions and page views.

    Args:
        property_id: GA4 property ID
        start_date: Start date YYYY-MM-DD (default: 28 days ago)
        end_date: End date YYYY-MM-DD (default: yesterday)
        row_limit: Max pages to return (default: 50)
    """
    ga = _get_analytics()
    df = ga.get_top_pages(property_id, start_date, end_date, row_limit)
    return df.to_json(orient="records", date_format="iso")


@mcp.tool()
def traffic_sources(
    property_id: str,
    start_date: str | None = None,
    end_date: str | None = None,
) -> str:
    """Get traffic sources breakdown from GA4.

    Args:
        property_id: GA4 property ID
        start_date: Start date YYYY-MM-DD (default: 28 days ago)
        end_date: End date YYYY-MM-DD (default: yesterday)
    """
    ga = _get_analytics()
    df = ga.get_traffic_sources(property_id, start_date, end_date)
    return df.to_json(orient="records", date_format="iso")


# --- Analysis tools ---


@mcp.tool()
def declining_pages(
    site_url: str,
    start_date: str | None = None,
    end_date: str | None = None,
    metric: str = "clicks",
    threshold: float = -0.2,
) -> str:
    """Find pages with declining performance in Search Console.

    Compares the first half of the date range to the second half.

    Args:
        site_url: Search Console site URL
        start_date: Start date YYYY-MM-DD (default: 28 days ago)
        end_date: End date YYYY-MM-DD (default: yesterday)
        metric: Metric to check decline on (clicks, impressions, ctr, position)
        threshold: Minimum percent change to flag (default: -0.2 = 20% decline)
    """
    sc = _get_search_console()
    df = sc.query_performance(
        site_url=site_url,
        start_date=start_date,
        end_date=end_date,
        dimensions=["page", "date"],
    )
    result = detect_declining_pages(df, metric=metric, threshold=threshold)
    return result.to_json(orient="records")


@mcp.tool()
def keyword_opportunities(
    site_url: str,
    start_date: str | None = None,
    end_date: str | None = None,
    min_impressions: int = 100,
    min_position: float = 5.0,
    max_position: float = 20.0,
) -> str:
    """Find keyword opportunities: high impressions but poor ranking.

    These are queries where you're visible but not ranking well — potential quick wins.

    Args:
        site_url: Search Console site URL
        start_date: Start date YYYY-MM-DD (default: 28 days ago)
        end_date: End date YYYY-MM-DD (default: yesterday)
        min_impressions: Minimum impressions to consider (default: 100)
        min_position: Minimum average position (default: 5.0)
        max_position: Maximum average position (default: 20.0)
    """
    sc = _get_search_console()
    df = sc.query_performance(
        site_url=site_url,
        start_date=start_date,
        end_date=end_date,
        dimensions=["query"],
    )
    result = find_keyword_opportunities(
        df,
        min_impressions=min_impressions,
        min_position=min_position,
        max_position=max_position,
    )
    return result.to_json(orient="records")


@mcp.tool()
def detect_anomalies(
    property_id: str,
    metric: str = "sessions",
    start_date: str | None = None,
    end_date: str | None = None,
    std_threshold: float = 2.0,
) -> str:
    """Detect traffic anomalies (spikes and drops) in GA4 data.

    Args:
        property_id: GA4 property ID
        metric: Metric to check (default: sessions)
        start_date: Start date YYYY-MM-DD (default: 28 days ago)
        end_date: End date YYYY-MM-DD (default: yesterday)
        std_threshold: Number of standard deviations to flag (default: 2.0)
    """
    ga = _get_analytics()
    df = ga.run_report(
        property_id=property_id,
        metrics=[metric],
        dimensions=["date"],
        start_date=start_date,
        end_date=end_date,
    )
    result = traffic_anomalies(df, metric=metric, std_threshold=std_threshold)
    return result.to_json(orient="records", date_format="iso")


@mcp.tool()
def search_analytics_crossref(
    site_url: str,
    property_id: str,
    start_date: str | None = None,
    end_date: str | None = None,
) -> str:
    """Cross-reference Search Console data with GA4 analytics per page.

    Shows search performance alongside on-site engagement for each page.

    Args:
        site_url: Search Console site URL
        property_id: GA4 property ID
        start_date: Start date YYYY-MM-DD (default: 28 days ago)
        end_date: End date YYYY-MM-DD (default: yesterday)
    """
    sc = _get_search_console()
    ga = _get_analytics()

    search_df = sc.query_performance(
        site_url=site_url,
        start_date=start_date,
        end_date=end_date,
        dimensions=["page", "date"],
    )
    analytics_df = ga.get_top_pages(
        property_id=property_id,
        start_date=start_date,
        end_date=end_date,
        row_limit=1000,
    )

    result = cross_reference_search_analytics(search_df, analytics_df)
    return result.to_json(orient="records")


@mcp.tool()
def sitemap_status(site_url: str) -> str:
    """List all submitted sitemaps and their status for a Search Console site.

    Returns path, submission time, pending state, errors, warnings, and
    content breakdown (type, submitted count, indexed count) per sitemap.

    Args:
        site_url: Search Console site URL (e.g., "https://example.com" or "sc-domain:example.com")
    """
    sc = _get_search_console()
    result = sc.list_sitemaps(site_url)
    return json.dumps(result, indent=2)


@mcp.tool()
def inspect_url(url: str, site_url: str) -> str:
    """Inspect a URL using Google's URL Inspection API.

    Returns indexing status, crawl info, canonical URLs, and mobile usability verdict.

    Args:
        url: The URL to inspect (must belong to the site)
        site_url: Search Console site URL
    """
    sc = _get_search_console()
    result = sc.inspect_url(url, site_url)
    return json.dumps(result, indent=2)


@mcp.tool()
def coverage_audit(
    site_url: str,
    urls: list[str] | None = None,
    include_all: bool = False,
) -> str:
    """Audit index coverage for all URLs in a site's sitemaps.

    Inspects each URL via the URL Inspection API and groups results by coverage state.
    By default only returns URLs with issues (verdict != PASS).

    If no URLs are provided, they are automatically extracted from the site's submitted sitemaps.
    Rate-limited to ~2 requests/second to avoid API quota issues.

    Args:
        site_url: Search Console site URL (e.g., "https://example.com" or "sc-domain:example.com")
        urls: Optional list of specific URLs to inspect. If omitted, URLs are fetched from sitemaps.
        include_all: If True, include all URLs in results, not just those with issues (default: False)
    """
    sc = _get_search_console()
    result = sc.coverage_audit(site_url, urls=urls, include_all=include_all)
    return json.dumps(result, indent=2)


@mcp.tool()
def content_quality_check(
    html: str,
    seo_title: str = "",
    meta_description: str = "",
    affiliate_domains: list[str] | None = None,
) -> str:
    """Run SEO and content quality checks on a page.

    Checks: title length (max 60), meta description (120-155 chars), heading hierarchy,
    AI clichés, affiliate link compliance (rel attributes).

    Args:
        html: The page HTML content
        seo_title: The SEO title / <title> tag content
        meta_description: The meta description
        affiliate_domains: Domains to check for rel attributes (default: amazon, amzn)
    """
    issues = run_all_checks(html, seo_title, meta_description, affiliate_domains)
    return json.dumps(issues, indent=2, ensure_ascii=False)


@mcp.tool()
def duplicate_content_check(
    pages: dict[str, str],
    min_words: int = 7,
) -> str:
    """Check for duplicate phrases across multiple pages.

    Finds n-gram overlaps that signal copied or templated content.
    Google penalizes duplicate content across pages on the same site.

    Args:
        pages: Dict of {page_slug: page_text_content}
        min_words: Minimum consecutive words to flag as duplicate (default: 7)
    """
    issues = check_duplicate_phrases(pages, min_words)
    return json.dumps(issues, indent=2, ensure_ascii=False)


def main():
    mcp.run()
