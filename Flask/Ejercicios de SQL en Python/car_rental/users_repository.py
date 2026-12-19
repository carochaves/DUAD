from datetime import date

from car_rental.db import get_connection
from car_rental.repository_queries import list_rows


FIELDS = {
    "id": int,
    "full_name": str,
    "email": str,
    "username": str,
    "date_of_birth": date.fromisoformat,
    "status": str,
}


def list_users(filters):
    return list_rows("users", FIELDS, filters)


def create_user(full_name, email, username, password, date_of_birth):
    with get_connection() as connection:
        return connection.execute(
            """
            INSERT INTO lyfter_car_rental.users
                (full_name, email, username, password_hash, date_of_birth)
            VALUES (%s, %s, %s, crypt(%s, gen_salt('bf')), %s)
            RETURNING id, full_name, email, username, date_of_birth, status
            """,
            (full_name, email, username, password, date_of_birth),
        ).fetchone()


def update_status(user_id, status):
    with get_connection() as connection:
        return connection.execute(
            """
            UPDATE lyfter_car_rental.users
            SET status = %s
            WHERE id = %s
            RETURNING id, username, status
            """,
            (status, user_id),
        ).fetchone()