import numpy as np
import pandas as pd
from src.clean_data import clean_retail_data

COLS = ["Invoice", "StockCode", "Description", "Quantity",
        "InvoiceDate", "Price", "Customer ID", "Country"]


def make_df():
    d = pd.Timestamp("2010-01-01 10:00")
    rows = [
        ["1", "85123A", "MUG", 2, d, 2.5, 1.0, "United Kingdom"],      # normal
        ["2", "B", "Adjust bad debt", 1, d, 10.0, np.nan, "United Kingdom"],  # dropped: code B
        ["3", "22222", "FREE", 1, d, 0.0, np.nan, "United Kingdom"],   # dropped: price 0, no customer
        ["4", "33333", None, 1, d, 1.0, 2.0, "France"],                # description filled
        ["1", "85123A", "MUG", 2, d, 2.5, 1.0, "United Kingdom"],      # exact duplicate, dropped
        ["5", "m", "Manual", 1, d, 5.0, 3.0, "Germany"],               # m becomes M, flagged
        ["6", "TEST001", "test", 1, d, 1.0, 4.0, "Germany"],           # dropped
        ["7", "POST", "Postage", 1, d, 18.0, 5.0, "France"],           # kept, flagged
    ]
    return pd.DataFrame(rows, columns=COLS)


def test_drops_and_dedupes():
    out = clean_retail_data(make_df())
    assert set(out["StockCode"]) == {"85123A", "33333", "M", "POST"}
    assert len(out) == 4


def test_missing_description_filled():
    out = clean_retail_data(make_df())
    assert out.loc[out["StockCode"] == "33333", "Description"].iloc[0] == "Unknown"


def test_non_product_flags():
    out = clean_retail_data(make_df()).set_index("StockCode")
    assert out.loc["POST", "is_non_product"]
    assert out.loc["M", "is_non_product"]
    assert not out.loc["85123A", "is_non_product"]


def test_input_not_modified():
    df = make_df()
    before = df.copy()
    clean_retail_data(df)
    pd.testing.assert_frame_equal(df, before)