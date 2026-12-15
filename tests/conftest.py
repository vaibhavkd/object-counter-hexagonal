import os
import time
import uuid

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import make_conninfo

ADMIN_DSN = os.environ.get('TEST_POSTGRES_ADMIN_DSN', 'postgresql://postgres:postgres@localhost:5432/postgres')


def _connect_to_admin_database(wait_seconds: int) -> psycopg.Connection:
    deadline = time.monotonic() + wait_seconds
    while True:
        try:
            return psycopg.connect(ADMIN_DSN, autocommit=True, connect_timeout=2)
        except psycopg.OperationalError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(1)


@pytest.fixture
def postgres_dsn(request):
    """A DSN for a throwaway PostgreSQL database, dropped after the test.

    Integration tests are skipped when PostgreSQL is not reachable;
    end-to-end tests wait for it and fail, because they were explicitly requested.
    """
    is_e2e = request.node.get_closest_marker('e2e') is not None
    try:
        admin = _connect_to_admin_database(wait_seconds=30 if is_e2e else 0)
    except psycopg.OperationalError as error:
        if is_e2e:
            pytest.fail(f"PostgreSQL is not reachable, start it with 'make postgres-up': {error}")
        pytest.skip(f"PostgreSQL is not reachable: {error}")

    database = f"counter_test_{uuid.uuid4().hex}"
    admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(database)))
    yield make_conninfo(ADMIN_DSN, dbname=database)
    admin.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(database)))
    admin.close()
