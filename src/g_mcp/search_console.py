"""Google Search Console API wrapper."""

from datetime import date, timedelta

import pandas as pd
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
