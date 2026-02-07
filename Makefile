PYTHON ?= python

.PHONY: setup install-ingestion install-modeling test ingestion-run dbt-deps dbt-build model-train

setup: install-ingestion install-modeling
	$(PYTHON) -m pip install "dbt-bigquery>=1.9.0"

install-ingestion:
	$(PYTHON) -m pip install -e "./ingestion[dev]"

install-modeling:
	$(PYTHON) -m pip install -e "./modeling[dev]"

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
