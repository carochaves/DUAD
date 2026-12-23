from datetime import date

from car_rental.db import get_connection
from car_rental.repository_queries import list_rows


FIELDS = {
    "id": int,
    "user_id": int,
    "car_id": int,
    "rental_date": date.fromisoformat,
    "status": str,
}


def list_rentals(filters):
    return list_rows("rentals", FIELDS, filters)


def create_rental(user_id, car_id):
    with get_connection() as connection:
        user = connection.execute(
            """
            SELECT status
            FROM lyfter_car_rental.users
            WHERE id = %s
            FOR SHARE
            """,
            (user_id,),
        ).fetchone()

        if user is None:
            return None, "user_not_found"

        if user["status"] != "active":
            return None, "user_inactive"

        car = connection.execute(
            """
            SELECT status
            FROM lyfter_car_rental.cars
            WHERE id = %s
            FOR UPDATE
            """,
            (car_id,),
        ).fetchone()

        if car is None:
            return None, "car_not_found"

        if car["status"] != "available":
            return None, "car_unavailable"

        connection.execute(
            """
            UPDATE lyfter_car_rental.cars
            SET status = 'rented'
            WHERE id = %s
            """,
            (car_id,),
        )

        rental = connection.execute(
            """
            INSERT INTO lyfter_car_rental.rentals (user_id, car_id)
            VALUES (%s, %s)
            RETURNING id, user_id, car_id, rental_date, status
            """,
            (user_id, car_id),
        ).fetchone()

    return rental, None


def update_status(rental_id, status):
    with get_connection() as connection:
        rental = connection.execute(
            """
            UPDATE lyfter_car_rental.rentals
            SET status = %s
            WHERE id = %s AND status = 'active'
            RETURNING id, car_id, status
            """,
            (status, rental_id),
        ).fetchone()

        if rental is None:
            existing_rental = connection.execute(
                "SELECT id FROM lyfter_car_rental.rentals WHERE id = %s",
                (rental_id,),
            ).fetchone()

            if existing_rental is None:
                return None, "rental_not_found"

            return None, "rental_not_active"

        car = connection.execute(
            """
            UPDATE lyfter_car_rental.cars
            SET status = 'available'
            WHERE id = %s
            RETURNING id, status
            """,
            (rental["car_id"],),
        ).fetchone()

    return {
        "rental_id": rental["id"],
        "rental_status": rental["status"],
        "car_id": car["id"],
        "car_status": car["status"],
    }, None