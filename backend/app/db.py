import os
from contextlib import contextmanager

import mysql.connector
from dotenv import load_dotenv


load_dotenv()


def connect():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME", "ecommerce_analytics"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
    )


@contextmanager
def cursor(dictionary=True):
    connection = connect()
    db_cursor = connection.cursor(dictionary=dictionary)
    try:
        yield db_cursor
    finally:
        db_cursor.close()
        connection.close()


def fetch_all(query, params=()):
    with cursor() as db_cursor:
        db_cursor.execute(query, params)
        return db_cursor.fetchall()


def fetch_one(query, params=()):
    with cursor() as db_cursor:
        db_cursor.execute(query, params)
        return db_cursor.fetchone()
