from typing import List

import psycopg
from pymongo import MongoClient

from counter.domain.models import ObjectCount
from counter.domain.ports import ObjectCountRepo


class CountInMemoryRepo(ObjectCountRepo):

    def __init__(self):
        self.store = dict()

    def read_values(self, object_classes: List[str] = None) -> List[ObjectCount]:
        if object_classes is None:
            return list(self.store.values())

        return [self.store[object_class] for object_class in object_classes if object_class in self.store]

    def update_values(self, new_values: List[ObjectCount]):
        for new_object_count in new_values:
            key = new_object_count.object_class
            try:
                stored_object_count = self.store[key]
                self.store[key] = ObjectCount(key, stored_object_count.count + new_object_count.count)
            except KeyError:
                self.store[key] = ObjectCount(key, new_object_count.count)


class CountMongoDBRepo(ObjectCountRepo):

    def __init__(self, host, port, database):
        self.__host = host
        self.__port = port
        self.__database = database

    def __get_counter_col(self):
        client = MongoClient(self.__host, self.__port)
        db = client[self.__database]
        counter_col = db.counter
        return counter_col

    def read_values(self, object_classes: List[str] = None) -> List[ObjectCount]:
        counter_col = self.__get_counter_col()
        query = {"object_class": {"$in": object_classes}} if object_classes else None
        counters = counter_col.find(query)
        object_counts = []
        for counter in counters:
            object_counts.append(ObjectCount(counter['object_class'], counter['count']))
        return object_counts

    def update_values(self, new_values: List[ObjectCount]):
        counter_col = self.__get_counter_col()
        for value in new_values:
            counter_col.update_one({'object_class': value.object_class}, {'$inc': {'count': value.count}}, upsert=True)


class CountPostgresRepo(ObjectCountRepo):

    def __init__(self, dsn: str):
        self.__dsn = dsn
        self.__create_table_if_missing()

    def __create_table_if_missing(self):
        with psycopg.connect(self.__dsn) as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS object_counts ("
                "object_class TEXT PRIMARY KEY, "
                "count BIGINT NOT NULL)")

    def read_values(self, object_classes: List[str] = None) -> List[ObjectCount]:
        with psycopg.connect(self.__dsn) as connection:
            if object_classes:
                rows = connection.execute(
                    "SELECT object_class, count FROM object_counts WHERE object_class = ANY(%s)",
                    (object_classes,))
            else:
                rows = connection.execute("SELECT object_class, count FROM object_counts")
            return [ObjectCount(object_class, count) for object_class, count in rows.fetchall()]

    def update_values(self, new_values: List[ObjectCount]):
        with psycopg.connect(self.__dsn) as connection:
            with connection.cursor() as cursor:
                cursor.executemany(
                    "INSERT INTO object_counts (object_class, count) VALUES (%s, %s) "
                    "ON CONFLICT (object_class) DO UPDATE SET count = object_counts.count + EXCLUDED.count",
                    [(value.object_class, value.count) for value in new_values])

