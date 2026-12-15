from io import BytesIO

from flask import Flask, request, jsonify
from werkzeug.exceptions import BadRequest

from counter import config


def parse_threshold(raw_threshold: str) -> float:
    try:
        threshold = float(raw_threshold)
    except ValueError:
        raise BadRequest("'threshold' must be a number")
    if not 0 <= threshold <= 1:
        raise BadRequest("'threshold' must be between 0 and 1")
    return threshold


def create_app():

    app = Flask(__name__)

    count_action = config.get_count_action()
    find_predictions_action = config.get_find_predictions_action()

    @app.errorhandler(BadRequest)
    def handle_bad_request(error):
        return jsonify(error=error.description), 400

    def read_request_image_and_threshold():
        threshold = parse_threshold(request.form.get('threshold', '0.5'))
        uploaded_file = request.files.get('file')
        if uploaded_file is None:
            raise BadRequest("'file' is required")
        image = BytesIO()
        uploaded_file.save(image)
        return image, threshold

    @app.route('/object-count', methods=['POST'])
    def object_detection():
        image, threshold = read_request_image_and_threshold()
        return jsonify(count_action.execute(image, threshold))

    @app.route('/predictions', methods=['POST'])
    def predictions():
        image, threshold = read_request_image_and_threshold()
        return jsonify(find_predictions_action.execute(image, threshold))

    return app


if __name__ == '__main__':
    app = create_app()
    app.run('0.0.0.0')
