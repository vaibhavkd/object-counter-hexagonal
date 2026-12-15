"""End-to-end tests: Flask API -> real TF Serving model -> real PostgreSQL.

Run them with `make test-e2e`, which starts the required containers.
"""
import json
import os
import time
from pathlib import Path

import pytest
import requests

from counter.entrypoints.webapp import create_app

pytestmark = pytest.mark.e2e

TFS_HOST = os.environ.get('TFS_HOST', 'localhost')
TFS_PORT = os.environ.get('TFS_PORT', '8501')
MODEL_NAME = os.environ.get('MODEL_NAME', 'ssd_mobilenet_v2')
MODEL_READY_TIMEOUT_SECONDS = 90
CAT_IMAGE = Path(__file__).parents[2] / 'resources' / 'images' / 'cat.jpg'


def _model_is_available() -> bool:
    try:
        status = requests.get(f"http://{TFS_HOST}:{TFS_PORT}/v1/models/{MODEL_NAME}", timeout=2).json()
        return any(version['state'] == 'AVAILABLE' for version in status['model_version_status'])
    except (requests.RequestException, KeyError, ValueError):
        return False


@pytest.fixture(scope='module')
def tf_serving():
    deadline = time.monotonic() + MODEL_READY_TIMEOUT_SECONDS
    while not _model_is_available():
        if time.monotonic() >= deadline:
            pytest.skip(
                "TF Serving model is not available on this host. "
                "If you are on Apple Silicon, the default tensorflow/serving image may crash with illegal instruction."
            )
        time.sleep(2)


@pytest.fixture
def client(tf_serving, postgres_dsn, monkeypatch):
    monkeypatch.setenv('ENV', 'prod')
    monkeypatch.setenv('COUNT_REPO', 'postgres')
    monkeypatch.setenv('POSTGRES_DSN', postgres_dsn)
    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


def post_cat_image(client, endpoint, threshold='0.5'):
    with open(CAT_IMAGE, 'rb') as image:
        response = client.post(endpoint, data={'threshold': threshold, 'file': (image, 'cat.jpg')},
                               content_type='multipart/form-data')
    assert response.status_code == 200
    return json.loads(response.data)


def test_predictions_find_the_cat_with_a_valid_box(client):
    predictions = post_cat_image(client, '/predictions')

    assert 'cat' in [prediction['class_name'] for prediction in predictions]
    for prediction in predictions:
        assert prediction['score'] >= 0.5
        assert all(0 <= coordinate <= 1 for coordinate in prediction['box'].values())


def test_object_count_is_persisted_in_the_database_between_requests(client):
    first = post_cat_image(client, '/object-count')
    second = post_cat_image(client, '/object-count')

    cats_per_image = next(count['count'] for count in first['current_objects'] if count['object_class'] == 'cat')
    total_cats = next(count['count'] for count in second['total_objects'] if count['object_class'] == 'cat')
    assert total_cats == 2 * cats_per_image
