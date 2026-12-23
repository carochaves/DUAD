import psycopg
from psycopg.rows import dict_row


def get_connection():
    return psycopg.connect(
        host="localhost",
        port=5432,
        dbname="car_rental",
        user="postgres",
        row_factory=dict_row,
    )