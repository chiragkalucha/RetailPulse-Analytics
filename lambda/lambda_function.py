import os
import urllib.parse

import boto3
import pandas as pd

s3 = boto3.client("s3")

RAW_PREFIX = "raw/"
OUT_KEY = "processed/retail_clean.parquet"


def clean_retail_data(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["StockCode"] = df["StockCode"].astype(str)
    df = df[df["StockCode"] != "B"]

    not_present = (df["Price"] == 0) & (df["Customer ID"].isna())
    df = df[~not_present]

    df["Description"] = df["Description"].fillna("Unknown")
    df = df.drop_duplicates()

    df["StockCode"] = df["StockCode"].replace({"m": "M"})

    codes_to_drop = ["TEST001", "TEST002", "BANK CHARGES", "AMAZONFEE", "S"]
    df = df[~df["StockCode"].isin(codes_to_drop)]

    codes_to_flag = ["POST", "DOT", "C2", "D", "ADJUST", "ADJUST2", "M"]
    df["is_non_product"] = df["StockCode"].isin(codes_to_flag)

    known_special_codes = codes_to_drop + codes_to_flag + [
        "DCGS0058", "DCGS0068", "DCGS0004", "DCGS0076", "DCGS0003", "DCGS0072",
        "gift_0001_80", "gift_0001_20", "DCGS0044", "gift_0001_10", "gift_0001_50",
        "DCGS0066N", "gift_0001_30", "PADS", "DCGS0069", "DCGS0070", "DCGS0075",
        "DCGS0041", "gift_0001_70", "DCGS0037", "DCGSSBOY", "DCGSSGIRL",
        "gift_0001_40", "SP1002", "DCGS0062",
    ]
    unexpected_codes = df[
        (~df["StockCode"].str[0].str.isdigit())
        & (~df["StockCode"].isin(known_special_codes))
    ]["StockCode"].unique()

    if len(unexpected_codes) > 0:
        print(f"WARNING: {len(unexpected_codes)} unrecognized non-product code(s): {list(unexpected_codes)}")
    return df


def lambda_handler(event, context):
    record = event["Records"][0]["s3"]
    bucket = record["bucket"]["name"]
    key = urllib.parse.unquote_plus(record["object"]["key"])
    print(f"Triggered by s3://{bucket}/{key}")

    # guard: only handle Excel files under raw/ (prevents loops and stray files)
    if not key.startswith(RAW_PREFIX) or not key.lower().endswith(".xlsx"):
        print("Ignored: not an .xlsx file under raw/")
        return {"status": "ignored", "key": key}

    local_in = "/tmp/input.xlsx"
    local_out = "/tmp/retail_clean.parquet"

    s3.download_file(bucket, key, local_in)

    sheets = pd.read_excel(local_in, sheet_name=None)
    df = pd.concat(sheets.values(), ignore_index=True)
    print(f"Raw rows: {len(df)}")

    df = clean_retail_data(df)

    for col in ["Invoice", "StockCode"]:
        df[col] = df[col].astype("string")
    df["Customer ID"] = df["Customer ID"].astype("Int64")
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    df.to_parquet(local_out, index=False,
                  coerce_timestamps="us", allow_truncated_timestamps=True)
    s3.upload_file(local_out, bucket, OUT_KEY)
    print(f"Clean rows: {len(df)} -> s3://{bucket}/{OUT_KEY}")

    os.remove(local_in)
    os.remove(local_out)
    return {"status": "ok", "rows": len(df), "output": OUT_KEY}