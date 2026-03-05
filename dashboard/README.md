# Biodiversity Dashboard

This Streamlit app consumes a static snapshot of `feat_species_location_day` and provides interactive filters for:

- Animal kind (iconic taxon)
- Species
- Grid cell
- Date window

It is intentionally not connected to iNaturalist/Open-Meteo APIs.

## Local run

```bash
cd dashboard
python -m pip install -r requirements.txt
streamlit run app.py
```

Set snapshot location:

```bash
$env:DASHBOARD_DATA_URI="dashboard/data/feat_species_location_day.parquet"
```

The default is:

- `data/feat_species_location_day.parquet` (when running from `dashboard/`)
- or `dashboard/data/feat_species_location_day.parquet` (when running from repo root or Docker)

## Docker

```bash
docker build -t biodiversity-dashboard ./dashboard
docker run -p 8501:8501 -e DASHBOARD_DATA_URI=/app/dashboard/data/feat_species_location_day.parquet -v "C:/path/to/snapshot:/app/dashboard/data" biodiversity-dashboard
```

## Minimal AWS hosting

1. Build and push the image to ECR.
2. Run from ECS/Fargate or App Runner.
3. Set `DASHBOARD_DATA_URI` to:
   - container-local path if snapshot is included in image/volume, or
   - `s3://bucket/path/to/feat_species_location_day.parquet`.
