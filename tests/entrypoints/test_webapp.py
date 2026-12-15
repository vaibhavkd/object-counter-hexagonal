import io
import json

import pytest

from pathlib import Path
from counter.entrypoints.webapp import create_app


@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

@pytest.fixture
def image_path():
    ref_dir = Path(__file__).parent
    return ref_dir.parent.parent / "resources" / "images" / "boy.jpg"


def test_object_detection(client, image_path):
    # Load the image from the path resource/boy.jpg
    with open(image_path, 'rb') as f:
        image_data = f.read()
    image = io.BytesIO(image_data)

    data = {
        'threshold': '0.9',
        'model_name': 'ssd_mobilenet_v2',
    }
    data['file'] = (image, 'test.jpg')

    # Make a test request to the object_detection endpoint
    response = client.post('/object-count', data = data,
        content_type='multipart/form-data', buffered=True)

    # Check that the count_action was called with the correct arguments and
    # and status code is correct(Integration test)
    assert response.status_code == 200
    assert json.loads(response.data) != None


def test_predictions_return_boxes_over_threshold(client, image_path):
    with open(image_path, 'rb') as f:
        data = {'threshold': '0.9', 'file': (io.BytesIO(f.read()), 'test.jpg')}

    response = client.post('/predictions', data=data, content_type='multipart/form-data')

    assert response.status_code == 200
    predictions = json.loads(response.data)
    assert [p['class_name'] for p in predictions] == ['cat']
    assert set(predictions[0]['box']) == {'xmin', 'ymin', 'xmax', 'ymax'}


@pytest.mark.parametrize('endpoint', ['/object-count', '/predictions'])
def test_missing_file_is_a_bad_request(client, endpoint):
    response = client.post(endpoint, data={'threshold': '0.5'}, content_type='multipart/form-data')

    assert response.status_code == 400
    assert "'file' is required" in json.loads(response.data)['error']


@pytest.mark.parametrize('threshold', ['abc', '1.5', '-0.1'])
def test_invalid_threshold_is_a_bad_request(client, image_path, threshold):
    with open(image_path, 'rb') as f:
        data = {'threshold': threshold, 'file': (io.BytesIO(f.read()), 'test.jpg')}

    response = client.post('/predictions', data=data, content_type='multipart/form-data')

    assert response.status_code == 400
    assert 'threshold' in json.loads(response.data)['error']
