PYTHON ?= python3
VENV = .venv
BIN = $(VENV)/bin
MODEL_NAME = ssd_mobilenet_v2
MODEL_FILE = tmp/model/$(MODEL_NAME)/1/saved_model.pb
MODEL_URL = http://download.tensorflow.org/models/object_detection/ssd_mobilenet_v2_coco_2018_03_29.tar.gz
NUM_CORES ?= $(shell getconf _NPROCESSORS_ONLN)

POSTGRES_DSN ?= postgresql://postgres:postgres@localhost:5432/prod_counter
COUNT_REPO ?= mongo
export PYTHONPATH = .

.PHONY: help setup model-setup run-dev run-prod tfserving-up mongo-up postgres-up services-up services-down test test-e2e clean

help:
	@echo "Setup"
	@echo "  make setup          Create the virtualenv and install dependencies"
	@echo "  make model-setup    Download the SSD MobileNet v2 model (skipped if present)"
	@echo "Run"
	@echo "  make run-dev        Run the API with fake detector and in-memory repo"
	@echo "  make services-up    Start TF Serving, MongoDB and PostgreSQL in Docker"
	@echo "  make run-prod       Run the API against the real services (COUNT_REPO=mongo|postgres)"
	@echo "  make services-down  Stop the Docker services"
	@echo "Quality"
	@echo "  make test           Run the unit and integration tests (databases are optional)"
	@echo "  make test-e2e       Start TF Serving and PostgreSQL, then run the end-to-end tests"

setup: $(BIN)/activate

$(BIN)/activate: requirements.txt
	$(PYTHON) -m venv $(VENV)
	$(BIN)/pip install -r requirements.txt
	@touch $(BIN)/activate

model-setup: $(MODEL_FILE)

$(MODEL_FILE):
	mkdir -p tmp/model/$(MODEL_NAME)/1
	curl -L -o tmp/model.tar.gz $(MODEL_URL)
	tar -xzf tmp/model.tar.gz -C tmp/model
	mv tmp/model/ssd_mobilenet_v2_coco_2018_03_29/saved_model/saved_model.pb tmp/model/$(MODEL_NAME)/1
	chmod -R 777 tmp/model
	rm -rf tmp/model.tar.gz tmp/model/ssd_mobilenet_v2_coco_2018_03_29

run-dev: setup
	ENV=dev $(BIN)/python -m counter.entrypoints.webapp

run-prod: setup
	ENV=prod COUNT_REPO=$(COUNT_REPO) POSTGRES_DSN=$(POSTGRES_DSN) $(BIN)/python -m counter.entrypoints.webapp

tfserving-up: model-setup
	-docker rm -f tfserving
	docker run --rm -d --name=tfserving -p 8501:8501 \
		--mount type=bind,source=$(CURDIR)/tmp/model,target=/models \
		-e OMP_NUM_THREADS=$(NUM_CORES) \
		-e TENSORFLOW_INTRA_OP_PARALLELISM=$(NUM_CORES) \
		-e MODEL_NAME=$(MODEL_NAME) \
		tensorflow/serving

mongo-up:
	-docker rm -f test-mongo
	docker run --rm -d --name test-mongo -p 27017:27017 mongo:latest

postgres-up:
	-docker rm -f test-postgres
	docker run --rm -d --name test-postgres -p 5432:5432 \
		-e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=prod_counter postgres:16

services-up: tfserving-up mongo-up postgres-up

services-down:
	-docker stop tfserving test-mongo test-postgres

test: setup
	$(BIN)/python -m pytest -q

test-e2e: setup tfserving-up postgres-up
	$(BIN)/python -m pytest -q -m e2e

clean:
	rm -rf $(VENV) .pytest_cache tmp/debug
