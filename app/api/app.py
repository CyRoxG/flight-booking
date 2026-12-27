import os
from datetime import datetime

import pymysql
from flask import Flask, jsonify, request
from prometheus_client import Counter, make_wsgi_app
from werkzeug.middleware.dispatcher import DispatcherMiddleware

app = Flask(__name__)
REQUESTS = Counter("api_requests_total", "Solicitudes", ["method", "status"])
BOOKINGS = Counter("bookings_total", "Reservas creadas")


def db():
    return pymysql.connect(
        host="db", user=os.environ["DB_USER"], password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"], cursorclass=pymysql.cursors.DictCursor)


@app.after_request
def count(response):
    REQUESTS.labels(request.method, response.status_code).inc()
    return response


def parse_flight(data):
    if not isinstance(data, dict):
        return None, "Datos de vuelo inválidos."
    code = str(data.get("code", "")).strip().upper()
    origin = str(data.get("origin", "")).strip().upper()
    destination = str(data.get("destination", "")).strip().upper()
    departure_raw = str(data.get("departure", "")).strip()
    seats_raw = data.get("seats", None)

    if not code or len(code) > 8 or not code.isalnum():
        return None, "El código debe tener entre 1 y 8 letras o números."
    if len(origin) != 3 or not origin.isalpha():
        return None, "El origen debe ser un código IATA de 3 letras."
    if len(destination) != 3 or not destination.isalpha():
        return None, "El destino debe ser un código IATA de 3 letras."
    if origin == destination:
        return None, "El origen y el destino deben ser diferentes."

    departure = None
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            departure = datetime.strptime(departure_raw, fmt)
            break
        except ValueError:
            continue
    if departure is None:
        return None, "La fecha y hora de salida no es válida."

    if isinstance(seats_raw, bool) or seats_raw is None or seats_raw == "":
        return None, "Los asientos deben ser un número entero mayor o igual a 0."
    if isinstance(seats_raw, float):
        if not seats_raw.is_integer():
            return None, "Los asientos deben ser un número entero mayor o igual a 0."
        seats_raw = int(seats_raw)
    if not isinstance(seats_raw, int):
        try:
            if str(seats_raw).strip().startswith(("-", "+")) and not str(seats_raw).strip().lstrip("-+").isdigit():
                raise ValueError()
            seats_raw = int(str(seats_raw).strip())
        except (ValueError, TypeError):
            return None, "Los asientos deben ser un número entero mayor o igual a 0."
    if seats_raw < 0:
        return None, "Los asientos deben ser un número entero mayor o igual a 0."

    return {
        "code": code,
        "origin": origin,
        "destination": destination,
        "departure": departure.strftime("%Y-%m-%d %H:%M:%S"),
        "seats": seats_raw,
    }, None


@app.get("/api/flights")
def flights():
    with db() as con, con.cursor() as cur:
        cur.execute("SELECT id, code, origin, destination, seats,"
                    " DATE_FORMAT(departure, '%Y-%m-%d %H:%i') departure"
                    " FROM flights ORDER BY departure")
        return jsonify(cur.fetchall())


@app.post("/api/flights")
def create_flight():
    flight, error = parse_flight(request.get_json(silent=True))
    if error:
        return jsonify(error=error), 400
    with db() as con, con.cursor() as cur:
        try:
            cur.execute(
                "INSERT INTO flights (code, origin, destination, departure, seats)"
                " VALUES (%s, %s, %s, %s, %s)",
                (flight["code"], flight["origin"], flight["destination"], flight["departure"], flight["seats"]))
            con.commit()
            flight_id = cur.lastrowid
        except pymysql.err.IntegrityError:
            con.rollback()
            return jsonify(error="Ya existe un vuelo con ese código."), 409
    return jsonify(id=flight_id), 201


@app.put("/api/flights/<int:flight_id>")
def update_flight(flight_id):
    flight, error = parse_flight(request.get_json(silent=True))
    if error:
        return jsonify(error=error), 400
    with db() as con, con.cursor() as cur:
        cur.execute("SELECT id FROM flights WHERE id=%s", (flight_id,))
        if not cur.fetchone():
            return jsonify(error="Vuelo no encontrado."), 404
        try:
            cur.execute(
                "UPDATE flights SET code=%s, origin=%s, destination=%s, departure=%s, seats=%s"
                " WHERE id=%s",
                (flight["code"], flight["origin"], flight["destination"], flight["departure"], flight["seats"], flight_id))
            con.commit()
        except pymysql.err.IntegrityError:
            con.rollback()
            return jsonify(error="Ya existe un vuelo con ese código."), 409
    return jsonify(ok=True)


@app.delete("/api/flights/<int:flight_id>")
def delete_flight(flight_id):
    with db() as con, con.cursor() as cur:
        cur.execute("SELECT id FROM flights WHERE id=%s", (flight_id,))
        if not cur.fetchone():
            return jsonify(error="Vuelo no encontrado."), 404
        cur.execute("SELECT COUNT(*) AS total FROM bookings WHERE flight_id=%s", (flight_id,))
        row = cur.fetchone()
        if row and row["total"] > 0:
            return jsonify(error="No se puede borrar: el vuelo tiene reservas."), 409
        try:
            cur.execute("DELETE FROM flights WHERE id=%s", (flight_id,))
            con.commit()
        except pymysql.err.IntegrityError:
            con.rollback()
            return jsonify(error="No se puede borrar: el vuelo tiene reservas."), 409
    return "", 204


@app.get("/api/bookings")
def bookings():
    with db() as con, con.cursor() as cur:
        cur.execute("SELECT b.id, f.code, f.origin, f.destination, p.name"
                    " FROM bookings b JOIN flights f ON f.id=b.flight_id"
                    " JOIN passengers p ON p.id=b.passenger_id WHERE p.document=%s",
                    (request.args.get("document", ""),))
        return jsonify(cur.fetchall())


@app.post("/api/bookings")
def book():
    data = request.get_json(silent=True) or {}
    name, doc, email = (str(data.get(k, "")).strip() for k in ("name", "document", "email"))
    flight = data.get("flight_id")
    if not (name and doc and "@" in email and isinstance(flight, int)
            and len(name) <= 100 and len(doc) <= 20 and len(email) <= 120):
        return jsonify(error="Revisa los datos del pasajero."), 400
    with db() as con, con.cursor() as cur:
        cur.execute("UPDATE flights SET seats=seats-1 WHERE id=%s AND seats>0", (flight,))
        if not cur.rowcount:
            return jsonify(error="No quedan asientos en ese vuelo."), 409
        # No sobrescribe los datos de un pasajero ya registrado
        cur.execute("INSERT INTO passengers (document,name,email) VALUES (%s,%s,%s)"
                    " ON DUPLICATE KEY UPDATE id=LAST_INSERT_ID(id)", (doc, name, email))
        try:
            cur.execute("INSERT INTO bookings (flight_id,passenger_id) VALUES (%s,%s)",
                        (flight, cur.lastrowid))
        except pymysql.err.IntegrityError:
            con.rollback()
            return jsonify(error="Ese pasajero ya tiene reserva en el vuelo."), 409
        booking = cur.lastrowid
        con.commit()
    BOOKINGS.inc()
    return jsonify(id=booking), 201


@app.delete("/api/bookings/<int:booking>")
def cancel(booking):
    with db() as con, con.cursor() as cur:
        cur.execute("SELECT b.flight_id FROM bookings b JOIN passengers p ON p.id=b.passenger_id"
                    " WHERE b.id=%s AND p.document=%s FOR UPDATE",
                    (booking, request.args.get("document", "")))
        row = cur.fetchone()
        if not row:
            return jsonify(error="Reserva no encontrada."), 404
        cur.execute("DELETE FROM bookings WHERE id=%s", (booking,))
        cur.execute("UPDATE flights SET seats=seats+1 WHERE id=%s", (row["flight_id"],))
        con.commit()
    return "", 204


app.wsgi_app = DispatcherMiddleware(app.wsgi_app, {"/metrics": make_wsgi_app()})
