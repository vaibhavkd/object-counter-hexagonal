# Object Counter Challenge

take-home assignment solution.

The app is still the same core idea from the starter project: send an image + threshold, detect objects, and return either counts or raw predictions.

I kept the hexagonal structure:
- `counter/entrypoints` for Flask routes
- `counter/domain` for use cases/business logic
- `counter/adapters` for external systems (detector + repos)

Model used here is SSD MobileNet v2 COCO and it is expected at:
- `tmp/model/ssd_mobilenet_v2/1/saved_model.pb`

If you want the full assignment breakdown (what changed task-by-task + interviewer Q&A), check:
- `ASSIGNMENT_SUBMISSION.md`

## What I added

- new endpoint: `POST /predictions`
- PostgreSQL adapter (`CountPostgresRepo`) in addition to in-memory + Mongo
- better request validation
- Makefile-based setup/run/test flow
- integration + e2e style tests

## Quick run

```bash
make setup
make model-setup
make run-dev
```

That starts local dev mode using fake detector + in-memory repo.

## Run with real services

Bring infra up:

```bash
make services-up
```

Run app in prod wiring:

```bash
COUNT_REPO=mongo make run-prod
```

or:

```bash
COUNT_REPO=postgres make run-prod
```

When done:

```bash
make services-down
```

## API

### `POST /object-count`

Form fields:
- `file` (required)
- `threshold` (optional, default `0.5`, must be between `0` and `1`)

Returns:
- `current_objects`
- `total_objects`

### `POST /predictions`

Form fields:
- `file` (required)
- `threshold` (optional, default `0.5`, must be between `0` and `1`)

Returns predictions over threshold with:
- `class_name`
- `score`
- `box` (`xmin`, `ymin`, `xmax`, `ymax`)

Validation notes:
- missing file returns `400`
- bad threshold returns `400`

## Example calls

```bash
curl -F "threshold=0.9" -F "file=@resources/images/cat.jpg" http://localhost:5000/object-count
curl -F "threshold=0.9" -F "file=@resources/images/cat.jpg" http://localhost:5000/predictions
```

## Tests

Default:

```bash
make test
```

This runs unit/integration tests. Some infra-backed tests skip automatically if Mongo/Postgres is not reachable.

E2E only:

```bash
make test-e2e
```

It starts TF Serving + Postgres and runs tests marked `e2e`.

Apple Silicon note:
- `tensorflow/serving` default image can crash with `Illegal instruction` on some ARM Macs.
- In that case, e2e tests skip instead of failing the whole suite.

## Useful env vars

- `ENV=dev|prod`
- `COUNT_REPO=mongo|postgres`
- `POSTGRES_DSN=postgresql://...`
- `TFS_HOST`, `TFS_PORT`, `MODEL_NAME`
- `DEBUG_IMAGES=1` (writes debug images to `tmp/debug`)

## Make targets

```bash
make help
```

Main targets:
- `setup`
- `model-setup`
- `run-dev`
- `services-up`
- `run-prod`
- `services-down`
- `test`
- `test-e2e`
- `clean`