import os

from counter.adapters.count_repo import CountMongoDBRepo, CountInMemoryRepo, CountPostgresRepo
from counter.adapters.object_detector import TFSObjectDetector, FakeObjectDetector
from counter.domain.actions import CountDetectedObjects, FindValidPredictions
from counter.domain.ports import ObjectDetector, ObjectCountRepo


def debug_images_enabled() -> bool:
    return os.environ.get('DEBUG_IMAGES', '0') == '1'


def dev_object_detector() -> ObjectDetector:
    return FakeObjectDetector()


def prod_object_detector() -> ObjectDetector:
    tfs_host = os.environ.get('TFS_HOST', 'localhost')
    tfs_port = os.environ.get('TFS_PORT', 8501)
    model_name = os.environ.get('MODEL_NAME', 'ssd_mobilenet_v2')
    return TFSObjectDetector(tfs_host, tfs_port, model_name)


def get_object_detector() -> ObjectDetector:
    env = os.environ.get('ENV', 'dev')
    return globals()[f"{env}_object_detector"]()


def get_find_predictions_action() -> FindValidPredictions:
    return FindValidPredictions(get_object_detector())


def dev_count_action() -> CountDetectedObjects:
    return CountDetectedObjects(dev_object_detector(), CountInMemoryRepo(), debug_images=debug_images_enabled())


def mongo_count_repo() -> ObjectCountRepo:
    mongo_host = os.environ.get('MONGO_HOST', 'localhost')
    mongo_port = os.environ.get('MONGO_PORT', 27017)
    mongo_db = os.environ.get('MONGO_DB', 'prod_counter')
    return CountMongoDBRepo(host=mongo_host, port=mongo_port, database=mongo_db)


def postgres_count_repo() -> ObjectCountRepo:
    default_dsn = 'postgresql://postgres:postgres@localhost:5432/prod_counter'
    return CountPostgresRepo(os.environ.get('POSTGRES_DSN', default_dsn))


def prod_count_repo() -> ObjectCountRepo:
    repo_type = os.environ.get('COUNT_REPO', 'mongo')
    return globals()[f"{repo_type}_count_repo"]()


def prod_count_action() -> CountDetectedObjects:
    return CountDetectedObjects(prod_object_detector(), prod_count_repo(), debug_images=debug_images_enabled())


def get_count_action() -> CountDetectedObjects:
    env = os.environ.get('ENV', 'dev')
    count_action_fn = f"{env}_count_action"
    return globals()[count_action_fn]()
