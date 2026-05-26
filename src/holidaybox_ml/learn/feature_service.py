import pandas as pd


class ForecastFeatureService:
    @staticmethod
    def build_weekly_sales_from_tables(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
        return ForecastFeatureService.build_walmart_store_sales(tables["train"])

    @staticmethod
    def build_walmart_store_sales(train: pd.DataFrame) -> pd.DataFrame:
        column_map = {
            "store": "store",
            "Store": "store",
            "date": "date",
            "Date": "date",
            "weekly_sales": "weekly_sales",
            "Weekly_Sales": "weekly_sales",
        }
        sales = train.rename(columns=column_map).copy()

        required_columns = {"store", "date", "weekly_sales"}
        missing_columns = required_columns - set(sales.columns)
        if missing_columns:
            raise KeyError(
                f"Walmart train table is missing columns: {sorted(missing_columns)}"
            )

        sales["date"] = pd.to_datetime(sales["date"], errors="coerce")
        sales = sales.dropna(subset=["date", "store", "weekly_sales"])

        weekly_sales = (
            sales.groupby(["date", "store"], as_index=False)
            .agg(units_sold=("weekly_sales", "mean"))
            .rename(columns={"date": "week_date", "store": "store_id"})
        )

        weekly_sales["store_id"] = weekly_sales["store_id"].astype(int)
        weekly_sales["units_sold"] = weekly_sales["units_sold"].astype(float)

        return weekly_sales

    @staticmethod
    def build_store_series(weekly_sales: pd.DataFrame, store_id: int) -> pd.DataFrame:
        g = weekly_sales[weekly_sales["store_id"] == store_id].copy()
        if g.empty:
            return g

        g["week_date"] = pd.to_datetime(g["week_date"])
        g = g.groupby(["week_date", "store_id"], as_index=False).agg(
            units_sold=("units_sold", "mean")
        )

        min_date = g["week_date"].min()
        max_date = g["week_date"].max()

        full_weeks = pd.date_range(start=min_date, end=max_date, freq="7D")
        full_df = pd.DataFrame({"week_date": full_weeks, "store_id": store_id})

        out = full_df.merge(g, on=["week_date", "store_id"], how="left")
        out["units_sold"] = out["units_sold"].fillna(0)

        return out.sort_values("week_date")

    @staticmethod
    def add_features(store_series: pd.DataFrame) -> pd.DataFrame:
        df = store_series.copy()
        df["week_date"] = pd.to_datetime(df["week_date"])
        df["day_of_week"] = df["week_date"].dt.dayofweek
        df["week_of_year"] = df["week_date"].dt.isocalendar().week.astype(int)
        df["month"] = df["week_date"].dt.month
        df["quarter"] = df["week_date"].dt.quarter
        df["day"] = df["week_date"].dt.day
        df["year"] = df["week_date"].dt.year
        df["is_weekend"] = df["day_of_week"].isin([5, 6]).astype(int)
        return df

    @staticmethod
    def add_time_series_features(store_series: pd.DataFrame) -> pd.DataFrame:
        df = ForecastFeatureService.add_features(store_series)
        df = df.sort_values("week_date").reset_index(drop=True)

        for lag in [1, 2, 4, 8, 13, 26, 52]:
            df[f"lag_{lag}"] = df["units_sold"].shift(lag)

        shifted = df["units_sold"].shift(1)
        df["rolling_mean_4"] = shifted.rolling(4, min_periods=1).mean()
        df["rolling_mean_8"] = shifted.rolling(8, min_periods=1).mean()
        df["rolling_mean_13"] = shifted.rolling(13, min_periods=1).mean()
        df["rolling_std_4"] = shifted.rolling(4, min_periods=2).std()
        df["expanding_mean"] = shifted.expanding(min_periods=1).mean()

        lag_columns = [col for col in df.columns if col.startswith("lag_")]
        rolling_columns = [
            "rolling_mean_4",
            "rolling_mean_8",
            "rolling_mean_13",
            "rolling_std_4",
            "expanding_mean",
        ]
        df[lag_columns + rolling_columns] = df[lag_columns + rolling_columns].bfill().fillna(0)

        return df

    @staticmethod
    def feature_columns() -> list[str]:
        return [
            "week_of_year",
            "month",
            "quarter",
            "year",
            "lag_1",
            "lag_2",
            "lag_4",
            "lag_8",
            "lag_13",
            "lag_26",
            "lag_52",
            "rolling_mean_4",
            "rolling_mean_8",
            "rolling_mean_13",
            "rolling_std_4",
            "expanding_mean",
        ]
