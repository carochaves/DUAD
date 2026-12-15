from datetime import date

from flask import Flask, jsonify, request
from psycopg import sql

from car_rental.db import get_connection

from psycopg.errors import UniqueViolation

app = Flask(__name__)

USER_FIELDS = {
    "id": int,
    "full_name": str,
    "email": str,
    "username": str,
    "date_of_birth": date.fromisoformat,
    "status": str,
}

CAR_FIELDS = {
    "id": int,
    "brand": str,
    "model": str,
    "manufacturing_year": int,
    "status": str,
}

RENTAL_FIELDS = {
    "id": int,
    "user_id": int,
    "car_id": int,
    "rental_date": date.fromisoformat,
    "status": str,
}


def list_records(table_name, fields):
    columns = sql.SQL(", ").join(sql.Identifier(field) for field in fields)
    query = sql.SQL("SELECT {} FROM {}").format(
        columns,
        sql.Identifier("lyfter_car_rental", table_name),
    )

    conditions = []
    values = []

    for field, value in request.args.items():
        if field not in fields:
            return jsonify({"error": f"Filtro no válido: {field}"}), 400

        try:
            values.append(fields[field](value))
        except ValueError:
            return jsonify({"error": f"Valor no válido para {field}"}), 400

        conditions.append(sql.SQL("{} = %s").format(sql.Identifier(field)))

    if conditions:
        query += sql.SQL(" WHERE ") + sql.SQL(" AND ").join(conditions)

    query += sql.SQL(" ORDER BY id")

    with get_connection() as connection:
        records = connection.execute(query, values).fetchall()

    for record in records:
        for field, value in record.items():
            if isinstance(value, date):
                record[field] = value.isoformat()

    return jsonify(records)


@app.get("/users")
def list_users():
    return list_records("users", USER_FIELDS)


@app.get("/cars")
def list_cars():
    return list_records("cars", CAR_FIELDS)


@app.get("/rentals")
def list_rentals():
    return list_records("rentals", RENTAL_FIELDS)

@app.post("/users")
def create_user():
    data = request.get_json(silent=True)
    required_fields = ("full_name", "email", "username", "password", "date_of_birth")

    if not isinstance(data, dict):
        return jsonify({"error": "Enviá un objeto JSON."}), 400

    for field in required_fields:
        value = data.get(field)
        if not isinstance(value, str) or not value.strip() or "\x00" in value:
            return jsonify({"error": f"El campo {field} debe ser un texto válido."}), 400

    try:
        birth_date = date.fromisoformat(data["date_of_birth"])
    except ValueError:
        return jsonify({"error": "Usá el formato AAAA-MM-DD para date_of_birth."}), 400

    if birth_date > date.today():
        return jsonify({"error": "La fecha de nacimiento no puede ser futura."}), 400

    password = data["password"]
    if len(password.encode("utf-8")) > 72:
        return jsonify({"error": "La contraseña debe tener como máximo 72 bytes."}), 400

    try:
        with get_connection() as connection:
            user = connection.execute(
                """
                INSERT INTO lyfter_car_rental.users
                    (full_name, email, username, password_hash, date_of_birth)
                VALUES (%s, %s, %s, crypt(%s, gen_salt('bf')), %s)
                RETURNING id, full_name, email, username, date_of_birth, status
                """,
                (
                    data["full_name"].strip(),
                    data["email"].strip(),
                    data["username"].strip(),
                    password,
                    birth_date,
                ),
            ).fetchone()
    except UniqueViolation:
        return jsonify({"error": "El correo o el username ya está registrado."}), 409

    user["date_of_birth"] = user["date_of_birth"].isoformat()
    return jsonify(user), 201

@app.post("/cars")
def create_car():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Enviá un objeto JSON."}), 400

    brand = data.get("brand")
    model = data.get("model")
    year = data.get("manufacturing_year")

    if not isinstance(brand, str) or not brand.strip() or "\x00" in brand:
        return jsonify({"error": "La marca debe ser un texto válido."}), 400

    if not isinstance(model, str) or not model.strip() or "\x00" in model:
        return jsonify({"error": "El modelo debe ser un texto válido."}), 400

    if type(year) is not int or not 1886 <= year <= date.today().year + 1:
        return jsonify({"error": "Ingresá un año de fabricación válido."}), 400

    with get_connection() as connection:
        car = connection.execute(
            """
            INSERT INTO lyfter_car_rental.cars (brand, model, manufacturing_year)
            VALUES (%s, %s, %s)
            RETURNING id, brand, model, manufacturing_year, status
            """,
            (brand.strip(), model.strip(), year),
        ).fetchone()

    return jsonify(car), 201

@app.post("/rentals")
def create_rental():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Enviá un objeto JSON."}), 400

    user_id = data.get("user_id")
    car_id = data.get("car_id")

    for field, value in (("user_id", user_id), ("car_id", car_id)):
        if type(value) is not int or not 1 <= value <= 2_147_483_647:
            return jsonify({"error": f"{field} debe ser un ID entero positivo válido."}), 400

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
            return jsonify({"error": "El usuario no existe."}), 404

        if user["status"] != "active":
            return jsonify({"error": "La cuenta del usuario debe estar activa."}), 409

        car = connection.execute(
            """
            UPDATE lyfter_car_rental.cars
            SET status = 'rented'
            WHERE id = %s AND status = 'available'
            RETURNING id
            """,
            (car_id,),
        ).fetchone()

        if car is None:
            return jsonify({"error": "El automóvil no existe o no está disponible."}), 409

        rental = connection.execute(
            """
            INSERT INTO lyfter_car_rental.rentals (user_id, car_id)
            VALUES (%s, %s)
            RETURNING id, user_id, car_id, rental_date, status
            """,
            (user_id, car_id),
        ).fetchone()

    rental["rental_date"] = rental["rental_date"].isoformat()
    return jsonify(rental), 201

def set_rental_status(rental_id, status):
    with get_connection() as connection:
        rental = connection.execute(
            """
            WITH updated_rental AS (
                UPDATE lyfter_car_rental.rentals
                SET status = %s
                WHERE id = %s AND status = 'active'
                RETURNING id, car_id, status
            )
            UPDATE lyfter_car_rental.cars AS car
            SET status = 'available'
            FROM updated_rental AS rental
            WHERE car.id = rental.car_id
            RETURNING rental.id AS rental_id,
                      rental.status AS rental_status,
                      car.id AS car_id,
                      car.status AS car_status
            """,
            (status, rental_id),
        ).fetchone()

        if rental is None:
            existing_rental = connection.execute(
                "SELECT id FROM lyfter_car_rental.rentals WHERE id = %s",
                (rental_id,),
            ).fetchone()

            if existing_rental is None:
                return jsonify({"error": "El alquiler no existe."}), 404

            return jsonify({"error": "Solo se puede cambiar un alquiler activo."}), 409

    return jsonify(rental), 200


def set_rental_status(rental_id, status):
    with get_connection() as connection:
        rental = connection.execute(
            """
            WITH updated_rental AS (
                UPDATE lyfter_car_rental.rentals
                SET status = %s
                WHERE id = %s AND status = 'active'
                RETURNING id, car_id, status
            )
            UPDATE lyfter_car_rental.cars AS car
            SET status = 'available'
            FROM updated_rental AS rental
            WHERE car.id = rental.car_id
            RETURNING rental.id AS rental_id,
                      rental.status AS rental_status,
                      car.id AS car_id,
                      car.status AS car_status
            """,
            (status, rental_id),
        ).fetchone()

        if rental is None:
            existing_rental = connection.execute(
                "SELECT id FROM lyfter_car_rental.rentals WHERE id = %s",
                (rental_id,),
            ).fetchone()

            if existing_rental is None:
                return jsonify({"error": "El alquiler no existe."}), 404

            return jsonify({"error": "Solo se puede cambiar un alquiler activo."}), 409

    return jsonify(rental), 200


@app.patch("/rentals/<int:rental_id>/complete")
def complete_rental(rental_id):
    return set_rental_status(rental_id, "completed")


@app.patch("/rentals/<int:rental_id>/status")
def update_rental_status(rental_id):
    data = request.get_json(silent=True)
    status = data.get("status") if isinstance(data, dict) else None

    if status not in ("completed", "cancelled"):
        return jsonify({"error": "Usá completed o cancelled."}), 400

    return set_rental_status(rental_id, status)


@app.patch("/users/<int:user_id>/status")
def update_user_status(user_id):
    data = request.get_json(silent=True)
    status = data.get("status") if isinstance(data, dict) else None

    if status not in ("active", "inactive", "delinquent"):
        return jsonify({"error": "Usá active, inactive o delinquent."}), 400

    return set_user_status(user_id, status)

def set_user_status(user_id, status):
    with get_connection() as connection:
        user = connection.execute(
            """
            UPDATE lyfter_car_rental.users
            SET status = %s
            WHERE id = %s
            RETURNING id, username, status
            """,
            (status, user_id),
        ).fetchone()

    if user is None:
        return jsonify({"error": "El usuario no existe."}), 404

    return jsonify(user), 200

@app.patch("/users/<int:user_id>/delinquent")
def flag_user_as_delinquent(user_id):
    return set_user_status(user_id, "delinquent")