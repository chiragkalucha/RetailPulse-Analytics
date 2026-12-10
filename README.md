# RetailPulse Analytics

![CI](https://github.com/chiragkalucha/RetailPulse-Analytics/actions/workflows/ci.yml/badge.svg)

End-to-end retail analytics project on the Online Retail II dataset (1,067,371 raw rows, Dec 2009 to Dec 2011): cleaning, SQL, statistics and modeling, an AWS batch pipeline, and a containerized, tested codebase.

## What it does

| Phase | Work | Where |
| --- | --- | --- |
| 1 | EDA and cleaning rules | `notebooks/eda1.ipynb`, `src/clean_data.py` |
| 2 | PostgreSQL schema and business queries | `sql/001_*.sql`, `sql/002_*.sql`, `src/load_to_postgres.py` |
| 3 | Hypothesis tests, anomaly checks, feature selection, high-value customer model (time-split, leak-free) | `notebooks/hypothesis_testing.ipynb`, `notebooks/model_training.ipynb` |
| 4 | AWS: S3 raw/processed zones, S3-triggered Lambda to Parquet, Athena, CloudWatch alarm | `lambda/`, `sql/003_athena_setup_and_validation.sql`, `docs/phase4_architecture.md` |
| 5 | Pinned dependencies, Docker image, pytest tests, GitHub Actions CI | `requirements.txt`, `Dockerfile`, `tests/`, `.github/workflows/ci.yml` |

## Results

- Cleaning: 1,067,371 rows reduced to 1,026,833.
- Parquet is 6.5 MB vs 47 MB for the cleaned Excel; a one-column Athena query scans 503 KB.
- Athena revenue by country matches PostgreSQL for the same period.
- Model: high-value customer classifier, test ROC-AUC 0.86 (time-split, no leakage).
- Lambda run: about 75 s per file, 1.1 GB memory used.

## Run it

Local (Python 3.14):

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python -m src.clean_to_parquet
```

Docker:

```
docker build -t retailpulse-pipeline .
docker run --rm -v "${PWD}/data:/app/data" retailpulse-pipeline
```

The raw file must be at `data/raw/online_retail_II.xlsx`; output is `data/processed/retail_clean.parquet`. Data and `.env` are not in the repo.

Tests:

```
pip install pytest
python -m pytest -q
```

## Known limitations

- Free-plan AWS account: Firehose and Kinesis are unavailable, so real-time ingestion is documented as design notes only.
- Cleaning logic exists in `src/clean_data.py` and inside the Lambda; a shared package would remove the drift risk.
- The charity code `CRUK` is flagged by a warning but not yet excluded.
- Deployment to AWS is manual; automating it with GitHub Actions is future work.