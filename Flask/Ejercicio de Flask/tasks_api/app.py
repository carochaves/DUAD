import json
from pathlib import Path
from threading import Lock

from flask import Flask, jsonify, request

app = Flask(__name__)

TASKS_FILE = Path(__file__).with_name("tasks.json")
VALID_STATUSES = ("Pending", "In Progress", "Completed")
tasks_lock = Lock()


def read_tasks():
    with TASKS_FILE.open(encoding="utf-8") as file:
        return json.load(file)


def save_tasks(tasks):
    temp_file = TASKS_FILE.with_suffix(".tmp")

    with temp_file.open("w", encoding="utf-8") as file:
        json.dump(tasks, file, ensure_ascii=False, indent=4)
        file.write("\n")

    temp_file.replace(TASKS_FILE)


def validate_task_fields(data):
    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        return "El título es obligatorio."

    description = data.get("description")
    if not isinstance(description, str) or not description.strip():
        return "La descripción es obligatoria."

    status = data.get("status")
    if not isinstance(status, str) or not status.strip():
        return "El estado es obligatorio."

    if status not in VALID_STATUSES:
        return "El estado debe ser Pending, In Progress o Completed."

    return None


@app.get("/tasks")
def get_tasks():
    with tasks_lock:
        tasks = read_tasks()

    status = request.args.get("status")

    if status is not None:
        filtered_tasks = []

        for task in tasks:
            if task["status"] == status:
                filtered_tasks.append(task)

        tasks = filtered_tasks

    return jsonify(tasks)


@app.post("/tasks")
def create_task():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Enviá un objeto JSON válido."}), 400

    task_id = data.get("id")
    if type(task_id) is not int or task_id < 1:
        return jsonify({"error": "El ID debe ser un entero positivo."}), 400

    error = validate_task_fields(data)
    if error:
        return jsonify({"error": error}), 400

    new_task = {
        "id": task_id,
        "title": data["title"].strip(),
        "description": data["description"].strip(),
        "status": data["status"],
    }

    with tasks_lock:
        tasks = read_tasks()

        for task in tasks:
            if task["id"] == task_id:
                return jsonify({"error": "Ya existe una tarea con ese ID."}), 409

        tasks.append(new_task)
        save_tasks(tasks)

    return jsonify(new_task), 201


@app.put("/tasks/<int:task_id>")
def update_task(task_id):
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Enviá un objeto JSON válido."}), 400

    if "id" in data and (type(data["id"]) is not int or data["id"] != task_id):
        return jsonify({"error": "El ID debe coincidir con el de la URL."}), 400

    error = validate_task_fields(data)
    if error:
        return jsonify({"error": error}), 400

    with tasks_lock:
        tasks = read_tasks()

        for task in tasks:
            if task["id"] == task_id:
                task["title"] = data["title"].strip()
                task["description"] = data["description"].strip()
                task["status"] = data["status"]
                save_tasks(tasks)
                return jsonify(task)

    return jsonify({"error": "No se encontró la tarea."}), 404


@app.delete("/tasks/<int:task_id>")
def delete_task(task_id):
    with tasks_lock:
        tasks = read_tasks()

        for index, task in enumerate(tasks):
            if task["id"] == task_id:
                tasks.pop(index)
                save_tasks(tasks)
                return "", 204

    return jsonify({"error": "No se encontró la tarea."}), 404