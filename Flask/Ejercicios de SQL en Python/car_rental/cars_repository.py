from car_rental.db import get_connection
from car_rental.repository_queries import list_rows


FIELDS = {
    "id": int,
    "brand": str,
    "model": str,
    "manufacturing_year": int,
    "status": str,
}


def list_cars(filters):
    return list_rows("cars", FIELDS, filters)


def create_car(brand, model, manufacturing_year):
    with get_connection() as connection:
        return connection.execute(
            """
            INSERT INTO lyfter_car_rental.cars (brand, model, manufacturing_year)
            VALUES (%s, %s, %s)
            RETURNING id, brand, model, manufacturing_year, status
            """,
            (brand, model, manufacturing_year),
        ).fetchone()


def update_status(car_id, status):
    with get_connection() as connection:
        current_car = connection.execute(
            """
            SELECT status
            FROM lyfter_car_rental.cars
            WHERE id = %s
            FOR UPDATE
            """,
            (car_id,),
        ).fetchone()

        if current_car is None:
            return None, "car_not_found"

        if current_car["status"] == "rented":
            return None, "car_rented"

        car = connection.execute(
            """
            UPDATE lyfter_car_rental.cars
            SET status = %s
            WHERE id = %s
            RETURNING id, brand, model, manufacturing_year, status
            """,
            (status, car_id),
        ).fetchone()

    return car, None