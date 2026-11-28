"""Google Analytics Data API (GA4) wrapper."""

from datetime import date, timedelta

import pandas as pd
from google.analytics.data_v1beta import BetaAnalyticsDataClient
from google.analytics.data_v1beta.types import (
    DateRange,
    Dimension,
    Metric,
    RunReportRequest,
)
from google.oauth2.credentials import Credentials


class Analytics:
    def __init__(self, credentials: Credentials):
        self.client = BetaAnalyticsDataClient(credentials=credentials)

    def run_report(
        self,
        property_id: str,
        metrics: list[str],
        dimensions: list[str] | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        row_limit: int = 1000,
    ) -> pd.DataFrame:
        if not start_date:
            start_date = (date.today() - timedelta(days=28)).isoformat()
        if not end_date:
            end_date = (date.today() - timedelta(days=1)).isoformat()
        if not dimensions:
            dimensions = ["date"]

        request = RunReportRequest(
            property=f"properties/{property_id}",
            date_ranges=[DateRange(start_date=start_date, end_date=end_date)],
            dimensions=[Dimension(name=d) for d in dimensions],
            metrics=[Metric(name=m) for m in metrics],
            limit=row_limit,
        )

        response = self.client.run_report(request)

        records = []
        for row in response.rows:
            record = {}
            for i, dim in enumerate(dimensions):
                record[dim] = row.dimension_values[i].value
            for i, met in enumerate(metrics):
                val = row.metric_values[i].value
                try:
                    record[met] = float(val)
                except ValueError:
                    record[met] = val
            records.append(record)

        return pd.DataFrame(records)

    def get_traffic_overview(
        self,
        property_id: str,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> pd.DataFrame:
        return self.run_report(
            property_id=property_id,
            metrics=[
                "sessions",
                "totalUsers",
                "newUsers",
                "bounceRate",
                "averageSessionDuration",
                "screenPageViews",
            ],
            dimensions=["date"],
            start_date=start_date,
            end_date=end_date,
        )

    def get_top_pages(
        self,
        property_id: str,
        start_date: str | None = None,
        end_date: str | None = None,
        row_limit: int = 50,
    ) -> pd.DataFrame:
        return self.run_report(
            property_id=property_id,
            metrics=["sessions", "screenPageViews", "bounceRate", "averageSessionDuration"],
            dimensions=["pagePath"],
            start_date=start_date,
            end_date=end_date,
            row_limit=row_limit,
        )

    def get_traffic_sources(
        self,
        property_id: str,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> pd.DataFrame:
        return self.run_report(
            property_id=property_id,
            metrics=["sessions", "totalUsers", "conversions"],
            dimensions=["sessionDefaultChannelGroup"],
            start_date=start_date,
            end_date=end_date,
        )
