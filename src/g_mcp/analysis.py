"""Analysis utilities for Search Console + Analytics data."""

import pandas as pd


def detect_declining_pages(
    df: pd.DataFrame,
    metric: str = "clicks",
    threshold: float = -0.2,
) -> pd.DataFrame:
    """Find pages with significant decline comparing recent half to earlier half."""
    if "date" not in df.columns or "page" not in df.columns:
        return pd.DataFrame()

    df["date"] = pd.to_datetime(df["date"])
    midpoint = df["date"].min() + (df["date"].max() - df["date"].min()) / 2

    early = df[df["date"] < midpoint].groupby("page")[metric].sum()
    late = df[df["date"] >= midpoint].groupby("page")[metric].sum()

    combined = pd.DataFrame({"early": early, "late": late}).fillna(0)
    combined["change_pct"] = (combined["late"] - combined["early"]) / combined["early"].replace(0, 1)
    declining = combined[combined["change_pct"] <= threshold].sort_values("change_pct")

    return declining.reset_index()


def find_keyword_opportunities(
    df: pd.DataFrame,
    min_impressions: int = 100,
    max_position: float = 20.0,
    min_position: float = 5.0,
) -> pd.DataFrame:
    """Find keywords with high impressions but poor ranking — easy wins."""
    if "query" not in df.columns:
        return pd.DataFrame()

    grouped = df.groupby("query").agg(
        clicks=("clicks", "sum"),
        impressions=("impressions", "sum"),
        avg_position=("position", "mean"),
        ctr=("ctr", "mean"),
    ).reset_index()

    opportunities = grouped[
        (grouped["impressions"] >= min_impressions)
        & (grouped["avg_position"] >= min_position)
        & (grouped["avg_position"] <= max_position)
    ].sort_values("impressions", ascending=False)

    return opportunities


def traffic_anomalies(
    df: pd.DataFrame,
    metric: str = "sessions",
    std_threshold: float = 2.0,
) -> pd.DataFrame:
    """Detect days with unusual traffic (above/below N standard deviations)."""
    if "date" not in df.columns or metric not in df.columns:
        return pd.DataFrame()

    df["date"] = pd.to_datetime(df["date"])
    df[metric] = pd.to_numeric(df[metric], errors="coerce")

    mean = df[metric].mean()
    std = df[metric].std()

    if std == 0:
        return pd.DataFrame()

    df["z_score"] = (df[metric] - mean) / std
    anomalies = df[df["z_score"].abs() >= std_threshold].copy()
    anomalies["direction"] = anomalies["z_score"].apply(lambda z: "spike" if z > 0 else "drop")

    return anomalies[["date", metric, "z_score", "direction"]].sort_values("date")


def cross_reference_search_analytics(
    search_df: pd.DataFrame,
    analytics_df: pd.DataFrame,
) -> pd.DataFrame:
    """Join Search Console page data with Analytics page data."""
    if search_df.empty or analytics_df.empty:
        return pd.DataFrame()

    search_pages = search_df.groupby("page").agg(
        clicks=("clicks", "sum"),
        impressions=("impressions", "sum"),
        avg_position=("position", "mean"),
        avg_ctr=("ctr", "mean"),
    ).reset_index()

    search_pages["page_path"] = search_pages["page"].str.replace(
        r"^https?://[^/]+", "", regex=True
    )

    analytics_col = "pagePath" if "pagePath" in analytics_df.columns else "page"
    analytics_pages = analytics_df.rename(columns={analytics_col: "page_path"})

    merged = search_pages.merge(analytics_pages, on="page_path", how="outer")
    return merged
