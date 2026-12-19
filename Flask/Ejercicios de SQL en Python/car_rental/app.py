from datetime import date

from flask import Flask, jsonify, request
from psycopg.errors import UniqueViolation

from car_rental import cars_repository, rentals_repository, users_repository


app = Flask(__name__)


def serialize_record(record):
    return {
        field: value.isoformat() if isinstance(value, date) else value
        for field, value in record.items()
    }


def list_response(fields, list_records):
    filters = {}

    for field, value in request.args.items():
        if field not in fields:
            return jsonify({"error": f"Filtro no válido: {field}"}), 400

        try:
            if "\x00" in value:
                raise ValueError

            filters[field] = fields[field](value)
        except ValueError:
            return jsonify({"error": f"Valor no válido para {field}"}), 400

    records = list_records(filters)
    return jsonify([serialize_record(record) for record in records])


def valid_text(value):
    return isinstance(value, str) and bool(value.strip()) and "\x00" not in value


def valid_id(value):
    return type(value) is int and 1 <= value <= 2_147_483_647


@app.get("/users")
def list_users():
    return list_response(users_repository.FIELDS, users_repository.list_users)


@app.get("/cars")
def list_cars():
    return list_response(cars_repository.FIELDS, cars_repository.list_cars)


@app.get("/rentals")
def list_rentals():
    return list_response(rentals_repository.FIELDS, rentals_repository.list_rentals)


@app.post("/users")
def create_user():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Enviá un objeto JSON."}), 400

    required_fields = ("full_name", "email", "username", "password", "date_of_birth")

    for field in required_fields:
        if not valid_text(data.get(field)):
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
        user = users_repository.create_user(
            data["full_name"].strip(),
            data["email"].strip(),
            data["username"].strip(),
            password,
            birth_date,
        )
    except UniqueViolation:
        return jsonify({"error": "El correo o el username ya está registrado."}), 409

    return jsonify(serialize_record(user)), 201


@app.post("/cars")
def create_car():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Enviá un objeto JSON."}), 400

    brand = data.get("brand")
    model = data.get("model")
    year = data.get("manufacturing_year")

    if not valid_text(brand):
        return jsonify({"error": "La marca debe ser un texto válido."}), 400

    if not valid_text(model):
        return jsonify({"error": "El modelo debe ser un texto válido."}), 400

    if type(year) is not int or not 1886 <= year <= date.today().year + 1:
        return jsonify({"error": "Ingresá un año de fabricación válido."}), 400

    car = cars_repository.create_car(brand.strip(), model.strip(), year)
    return jsonify(car), 201


@app.post("/rentals")
def create_rental():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Enviá un objeto JSON."}), 400

    user_id = data.get("user_id")
    car_id = data.get("car_id")

    for field, value in (("user_id", user_id), ("car_id", car_id)):
        if not valid_id(value):
            return jsonify({"error": f"{field} debe ser un ID entero positivo válido."}), 400

    rental, error = rentals_repository.create_rental(user_id, car_id)

    if error == "user_not_found":
        return jsonify({"error": "El usuario no existe."}), 404

    if error == "user_inactive":
        return jsonify({"error": "La cuenta del usuario debe estar activa."}), 409

    if error == "car_not_found":
        return jsonify({"error": "El automóvil no existe."}), 404

    if error == "car_unavailable":
        return jsonify({"error": "El automóvil no está disponible."}), 409

    return jsonify(serialize_record(rental)), 201


@app.patch("/cars/<int:car_id>/status")
def update_car_status(car_id):
    data = request.get_json(silent=True)
    status = data.get("status") if isinstance(data, dict) else None

    if status not in ("available", "disabled"):
        return jsonify({"error": "Usá available o disabled."}), 400

    car, error = cars_repository.update_status(car_id, status)

    if error == "car_not_found":
        return jsonify({"error": "El automóvil no existe."}), 404

    if error == "car_rented":
        return jsonify({"error": "El automóvil tiene un alquiler activo."}), 409

    return jsonify(car), 200


def set_user_status(user_id, status):
    user = users_repository.update_status(user_id, status)

    if user is None:
        return jsonify({"error": "El usuario no existe."}), 404

    return jsonify(user), 200


@app.patch("/users/<int:user_id>/status")
def update_user_status(user_id):
    data = request.get_json(silent=True)
    status = data.get("status") if isinstance(data, dict) else None

    if status not in ("active", "inactive", "delinquent"):
        return jsonify({"error": "Usá active, inactive o delinquent."}), 400

    return set_user_status(user_id, status)


@app.patch("/users/<int:user_id>/delinquent")
def flag_user_as_delinquent(user_id):
    return set_user_status(user_id, "delinquent")


def set_rental_status(rental_id, status):
    rental, error = rentals_repository.update_status(rental_id, status)

    if error == "rental_not_found":
        return jsonify({"error": "El alquiler no existe."}), 404

    if error == "rental_not_active":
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