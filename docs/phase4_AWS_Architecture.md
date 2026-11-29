# Phase 4: AWS Batch Pipeline

Excel in S3 is cleaned by an S3-triggered Lambda into Parquet, then queried with SQL in Athena. Region: `ap-southeast-2` (Sydney), AWS free plan.

## Architecture

```mermaid
flowchart LR
    A[online_retail_II.xlsx] -->|upload| B[S3 raw/]
    B -->|ObjectCreated, prefix raw/, suffix .xlsx| C[Lambda: clean to Parquet]
    C -->|PutObject| D[S3 processed/retail_clean.parquet]
    D --> E[Athena table retail_pulse.retail_clean]
    C -.->|logs, Errors metric| F[CloudWatch]
    F -.->|alarm retail-pulse-alarm| G[SNS email]
```

## Resources

| Resource | Name | Purpose |
| --- | --- | --- |
| S3 bucket | `retailpulse-<account-id>-ap-southeast-2-an` | Versioning on, SSE-S3, Block Public Access on |
| S3 prefixes | `raw/`, `processed/`, `athena-results/` | Untouched source, cleaned Parquet, Athena query output |
| Lambda | `retailpulse-raw-to-parquet` | Python 3.12, x86_64, layer `AWSSDKPandas-Python312`, 3,008 MB, 10 min timeout |
| IAM role | console-generated name `PowerUserRole` | `AWSLambdaBasicExecutionRole` plus inline policy: `s3:GetObject` on `raw/*`, `s3:PutObject` on `processed/*` |
| Athena | database `retail_pulse`, table `retail_clean` | External table over `processed/` (Parquet) |
| CloudWatch | alarm `retail-pulse-alarm` | Lambda `Errors` >= 1 in 5 min, notifies SNS topic by email |
| Cost control | AWS Budget, $5 monthly | Alert only, does not stop spending |

## Design decisions

- **Raw is never modified.** A wrong cleaning rule costs a re-run, not the data.
- **Trigger scoped to `raw/` and `.xlsx`.** The function also ignores any other key. The role cannot write to `raw/`, so a self-triggering loop is blocked twice.
- **Least privilege.** The role was created with `PowerUserAccess` by the console; replaced with a logs policy and a two-statement S3 policy.
- **One output file, replaced each run.** The Athena table needs one schema under `processed/`. Versioning keeps previous copies.
- **Identifiers stored as strings** (`invoice`, `stockcode`); `customer_id` as nullable integer; columns renamed to `snake_case` so Athena matches them by name.
- **Timestamps coerced to microseconds** for Athena compatibility.

## Results

| Check | Result |
| --- | --- |
| Rows: raw to clean | 1,067,371 to 1,026,833 |
| File size | Parquet 6.5 MB vs 47 MB cleaned Excel |
| Athena scan | 503 KB for a one-column query; 6.29 MB for `SELECT *` |
| Rows with `customer_id` | 797,832 of 1,026,833 (guest orders have none) |
| Revenue by country vs Postgres (same period, to 2010-12-09) | Top 5 match; UK differs by 0.01 (`double` vs `numeric(10,2)`) |
| Date coverage | Athena 2009-12-01 to 2011-12-09 (two years); Postgres one year |
| Duplicate rows | 2 of 1,026,833 |
| Lambda run | 74.9 s, 1,091 MB used of 3,008 MB |

## Debugging notes

- Wrong prefix typo (`pocessed/`): file landed in the wrong folder, found by reading the breadcrumb before upload.
- Column name mismatch (`Customer ID` vs `customer_id`): Athena returned all NULLs with no error. Check null counts after creating a table.
- `Runtime.ImportModuleError: numpy`: runtime Python 3.15 vs layer built for 3.12. Failed at init, before function code ran.
- Two Excel sheets meant two years of data; compare date ranges before comparing totals.

## Monitoring

- **Failure alarm (built, tested):** a test event `{}` raised `KeyError`, the alarm went to In alarm, an email arrived, and it returned to OK after a good run.
- **Absence alarm (not built):** `Invocations` below 1 over the expected interval, missing data treated as breaching. Needs a regular delivery schedule.

## Limitations

- Amazon Data Firehose and Kinesis are paid-plan only on this account, so real-time ingestion is design notes only.
- Excel is a heavy input format; a source system would normally deliver CSV or Parquet.
- Cleaning logic exists in two places (`src/clean_data.py` and the Lambda). A shared package would remove the drift risk.
- `CRUK` (charity entry) is flagged by the validation warning but not yet excluded.
- Price is `double` in Athena; `decimal(10,2)` is safer for money.

## Next

Phase 5: Docker, CI/CD, deployment.