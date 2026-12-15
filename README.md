# NIQ Innovation Enablement - Object Counter Challenge

This repository implements the take-home assignment using a hexagonal architecture.

Core layers:
- `counter/entrypoints`: Flask API routes and request/response validation.
- `counter/domain`: use cases and business logic.
- `counter/adapters`: infrastructure adapters (detector and repositories).

Model used: SSD MobileNet v2 COCO (`tmp/model/ssd_mobilenet_v2/1/saved_model.pb`).

## Assignment deliverables in this repo

Implemented items:
1. New predictions endpoint: `POST /predictions`.
2. Relational repository adapter: PostgreSQL `CountPostgresRepo`.
3. Source code review improvements.
4. Implemented improvements (input validation, logging cleanup, opt-in debug images, Makefile automation).
5. Multi-model setup design proposal.
6. Testing enhancements (adapter integration contract tests + e2e suite).

Detailed task answers, file mapping, and interviewer Q&A are in:
- `ASSIGNMENT_SUBMISSION.md`

## Quick start

### 1) Setup environment

```bash
make setup
```

### 2) Ensure model exists

If the model is already present in `tmp/model`, this is a no-op.

```bash
make model-setup
```

### 3) Run app in dev mode (fake detector + in-memory repo)

```bash
make run-dev
```

### 4) Run real services and prod mode

Start services:

```bash
make services-up
```

Run app against real services:

```bash
COUNT_REPO=mongo make run-prod
```

or with PostgreSQL:

```bash
COUNT_REPO=postgres make run-prod
```

Stop services:

```bash
make services-down
```

## API endpoints

### `POST /object-count`

Input (multipart form-data):
- `file`: image file (required)
- `threshold`: float in `[0, 1]` (optional, defaults to `0.5`)

Output:
- `current_objects`: counts in current image above threshold
- `total_objects`: persisted cumulative counts

### `POST /predictions`

Input (multipart form-data):
- `file`: image file (required)
- `threshold`: float in `[0, 1]` (optional, defaults to `0.5`)

Output:
- list of predictions over threshold with `class_name`, `score`, and normalized `box`

### Validation behavior

- Missing `file` returns HTTP `400`.
- Invalid threshold (non-number or outside `[0, 1]`) returns HTTP `400`.

## Examples

Count endpoint:

```bash
curl -F "threshold=0.9" -F "file=@resources/images/cat.jpg" http://localhost:5000/object-count
```

Predictions endpoint:

```bash
curl -F "threshold=0.9" -F "file=@resources/images/cat.jpg" http://localhost:5000/predictions
```

## Tests

Default test suite:

```bash
make test
```

- Includes unit and integration tests.
- Repository contract tests run for in-memory, MongoDB, and PostgreSQL adapters.
- External-service-backed tests skip automatically if the service is unreachable.

End-to-end tests:

```bash
make test-e2e
```

- Starts TF Serving and PostgreSQL through Makefile.
- Runs only tests marked `e2e`.

Note for Apple Silicon:
- The default `tensorflow/serving` image may fail with `Illegal instruction` due amd64/AVX expectations.
- In that case, e2e tests are skipped instead of failing the full test run.

## Useful configuration

- `ENV=dev|prod`
- `COUNT_REPO=mongo|postgres`
- `POSTGRES_DSN=postgresql://...`
- `TFS_HOST`, `TFS_PORT`, `MODEL_NAME`
- `DEBUG_IMAGES=1` to write debug images to `tmp/debug`

## Make targets

```bash
make help
```

Primary targets:
- `setup`
- `model-setup`
- `run-dev`
- `services-up`
- `run-prod`
- `services-down`
- `test`
- `test-e2e`
- `clean`