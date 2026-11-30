"""Google Search Console API wrapper."""

import time
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import date, timedelta

import pandas as pd
import requests as http_requests
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials


class SearchConsole:
    def __init__(self, credentials: Credentials):
        self.service = build("searchconsole", "v1", credentials=credentials)

    def list_sites(self) -> list[dict]:
        response = self.service.sites().list().execute()
        return response.get("siteEntry", [])

    def query_performance(
        self,
        site_url: str,
        start_date: str | None = None,
        end_date: str | None = None,
        dimensions: list[str] | None = None,
        row_limit: int = 1000,
        dimension_filter_groups: list[dict] | None = None,
    ) -> pd.DataFrame:
        if not start_date:
            start_date = (date.today() - timedelta(days=28)).isoformat()
        if not end_date:
            end_date = (date.today() - timedelta(days=1)).isoformat()
        if not dimensions:
            dimensions = ["query", "page", "date"]

        body = {
            "startDate": start_date,
            "endDate": end_date,
            "dimensions": dimensions,
            "rowLimit": row_limit,
        }
        if dimension_filter_groups:
            body["dimensionFilterGroups"] = dimension_filter_groups

        response = (
            self.service.searchanalytics()
            .query(siteUrl=site_url, body=body)
            .execute()
        )

        rows = response.get("rows", [])
        if not rows:
            return pd.DataFrame(columns=dimensions + ["clicks", "impressions", "ctr", "position"])

        records = []
        for row in rows:
            record = dict(zip(dimensions, row["keys"]))
            record["clicks"] = row["clicks"]
            record["impressions"] = row["impressions"]
            record["ctr"] = row["ctr"]
            record["position"] = row["position"]
            records.append(record)

        return pd.DataFrame(records)

    def list_sitemaps(self, site_url: str) -> list[dict]:
        try:
            response = self.service.sitemaps().list(siteUrl=site_url).execute()
        except Exception as e:
            return [{"error": str(e)}]

        sitemaps = response.get("sitemap", [])
        results = []
        for s in sitemaps:
            results.append({
                "path": s.get("path"),
                "lastSubmitted": s.get("lastSubmitted"),
                "isPending": s.get("isPending"),
                "isSitemapsIndex": s.get("isSitemapsIndex"),
                "lastDownloaded": s.get("lastDownloaded"),
                "warnings": s.get("warnings", 0),
                "errors": s.get("errors", 0),
                "contents": s.get("contents", []),
            })
        return results

    def inspect_url(self, url: str, site_url: str) -> dict:
        try:
            response = (
                self.service.urlInspection()
                .index()
                .inspect(body={"inspectionUrl": url, "siteUrl": site_url})
                .execute()
            )
        except Exception as e:
            return {"error": str(e)}

        result = response.get("inspectionResult", {})
        index_status = result.get("indexStatusResult", {})
        mobile = result.get("mobileUsabilityResult", {})

        return {
            "coverageState": index_status.get("coverageState"),
            "robotsTxtState": index_status.get("robotsTxtState"),
            "indexingState": index_status.get("indexingState"),
            "lastCrawlTime": index_status.get("lastCrawlTime"),
            "pageFetchState": index_status.get("pageFetchState"),
            "googleCanonical": index_status.get("googleCanonical"),
            "userCanonical": index_status.get("userCanonical"),
            "verdict": index_status.get("verdict"),
            "mobileUsabilityVerdict": mobile.get("verdict"),
        }

    def _fetch_sitemap_urls(self, site_url: str) -> list[str]:
        """Fetch all URLs from submitted sitemaps."""
        sitemaps = self.list_sitemaps(site_url)
        if not sitemaps or (len(sitemaps) == 1 and "error" in sitemaps[0]):
            return []

        ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        urls = []

        def parse_sitemap(sitemap_url: str) -> None:
            try:
                resp = http_requests.get(sitemap_url, timeout=10)
                resp.raise_for_status()
                root = ET.fromstring(resp.content)

                # Sitemap index — recurse into child sitemaps
                for child in root.findall("sm:sitemap/sm:loc", ns):
                    parse_sitemap(child.text.strip())

                # Regular sitemap — collect URLs
                for loc in root.findall("sm:url/sm:loc", ns):
                    urls.append(loc.text.strip())
            except Exception:
                pass

        for s in sitemaps:
            path = s.get("path")
            if path:
                parse_sitemap(path)

        return urls

    def coverage_audit(
        self,
        site_url: str,
        urls: list[str] | None = None,
        include_all: bool = False,
    ) -> dict:
        if urls is None:
            urls = self._fetch_sitemap_urls(site_url)

        if not urls:
            return {"summary": {}, "issues": [], "errors": [], "total_checked": 0}

        results = []
        errors = []

        for url in urls:
            try:
                inspection = self.inspect_url(url, site_url)
                if "error" in inspection:
                    errors.append({"url": url, "error": inspection["error"]})
                else:
                    results.append({"url": url, **inspection})
            except Exception as e:
                errors.append({"url": url, "error": str(e)})
            time.sleep(0.5)

        summary = dict(Counter(r.get("coverageState") for r in results))

        if include_all:
            issues = results
        else:
            issues = [r for r in results if r.get("verdict") != "PASS"]

        issue_fields = ["url", "coverageState", "verdict", "lastCrawlTime", "pageFetchState"]
        issues = [{k: r.get(k) for k in issue_fields} for r in issues]

        return {
            "summary": summary,
            "issues": issues,
            "errors": errors,
            "total_checked": len(urls),
        }
