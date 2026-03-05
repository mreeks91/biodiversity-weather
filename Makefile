PYTHON ?= python

.PHONY: setup install-ingestion install-modeling setup-dashboard test ingestion-run dbt-deps dbt-build model-train model-export dashboard-build dashboard-run

setup: install-ingestion install-modeling setup-dashboard
	$(PYTHON) -m pip install "dbt-redshift>=1.9.0"

install-ingestion:
	$(PYTHON) -m pip install -e "./ingestion[dev]"

install-modeling:
	$(PYTHON) -m pip install -e "./modeling[dev]"

setup-dashboard:
	$(PYTHON) -m pip install -r dashboard/requirements.txt

test:
	pytest ingestion/tests modeling/tests

ingestion-run:
	run-ingestion

dbt-deps:
	dbt deps --project-dir dbt --profiles-dir dbt/profiles

dbt-build:
	dbt build --project-dir dbt --profiles-dir dbt/profiles

model-train:
	train-model

model-export:
	export-features --output dashboard/data/feat_species_location_day.parquet

dashboard-build:
	docker build -t biodiversity-dashboard -f dashboard/Dockerfile .

dashboard-run:
	docker run --rm -p 8501:8501 \
		-e DASHBOARD_DATA_URI=/app/dashboard/data/feat_species_location_day.parquet \
		-v "$(CURDIR)/dashboard/data:/app/dashboard/data" \
		biodiversity-dashboard
