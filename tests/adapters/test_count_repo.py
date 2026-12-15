"""Contract tests: every ObjectCountRepo adapter must behave the same way."""
import os
import uuid

import pytest
from pymongo import MongoClient
from pymongo.errors import ServerSelectionTimeoutError

from counter.adapters.count_repo import CountInMemoryRepo, CountMongoDBRepo, CountPostgresRepo
from counter.domain.models import ObjectCount

MONGO_HOST = os.environ.get('MONGO_HOST', 'localhost')
MONGO_PORT = int(os.environ.get('MONGO_PORT', 27017))


@pytest.fixture
def in_memory_repo():
    return CountInMemoryRepo()


@pytest.fixture
def postgres_repo(postgres_dsn):
    return CountPostgresRepo(postgres_dsn)


@pytest.fixture
def mongo_repo():
    client = MongoClient(MONGO_HOST, MONGO_PORT, serverSelectionTimeoutMS=500)
    try:
        client.admin.command('ping')
    except ServerSelectionTimeoutError as error:
        pytest.skip(f"MongoDB is not reachable: {error}")
    database = f"counter_test_{uuid.uuid4().hex}"
    yield CountMongoDBRepo(MONGO_HOST, MONGO_PORT, database)
    client.drop_database(database)
    client.close()


@pytest.fixture(params=['in_memory_repo', 'postgres_repo', 'mongo_repo'])
def repo(request):
    return request.getfixturevalue(request.param)


def by_class(object_counts):
    return sorted(object_counts, key=lambda object_count: object_count.object_class)


def test_read_values_is_empty_for_a_new_repo(repo):
    assert repo.read_values() == []


def test_update_values_accumulates_counts_across_calls(repo):
    repo.update_values([ObjectCount('cat', 2), ObjectCount('dog', 1)])
    repo.update_values([ObjectCount('cat', 3)])

    assert by_class(repo.read_values()) == [ObjectCount('cat', 5), ObjectCount('dog', 1)]


def test_read_values_filters_by_object_class(repo):
    repo.update_values([ObjectCount('cat', 2), ObjectCount('dog', 1), ObjectCount('rabbit', 4)])

    assert by_class(repo.read_values(['cat', 'rabbit'])) == [ObjectCount('cat', 2), ObjectCount('rabbit', 4)]


def test_read_values_ignores_unknown_object_classes(repo):
    repo.update_values([ObjectCount('cat', 2)])

    assert repo.read_values(['unicorn']) == []
