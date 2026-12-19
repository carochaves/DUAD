from psycopg import sql

from car_rental.db import get_connection


def list_rows(table_name, fields, filters):
    columns = sql.SQL(", ").join(sql.Identifier(field) for field in fields)

    query = sql.SQL("SELECT {} FROM {}").format(
        columns,
        sql.Identifier("lyfter_car_rental", table_name),
    )

    conditions = []
    values = []

    for field, value in filters.items():
        conditions.append(sql.SQL("{} = %s").format(sql.Identifier(field)))
        values.append(value)

    if conditions:
        query += sql.SQL(" WHERE ") + sql.SQL(" AND ").join(conditions)

    query += sql.SQL(" ORDER BY id")

    with get_connection() as connection:
        return connection.execute(query, values).fetchall()