import os
import sqlite3

from dotenv import load_dotenv
from flask import Flask, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ["SECRET_KEY"]

DATABASE = os.path.join(app.instance_path, "reservas.sqlite3")
CANCHAS = ["Cancha Sintética 1", "Cancha Sintética 2", "Cancha Múltiple", "Cancha de Tenis"]
HORAS = [f"{h:02d}:00" for h in range(7, 22)]


def get_db():
    if "db" not in g:
        os.makedirs(app.instance_path, exist_ok=True)
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    os.makedirs(app.instance_path, exist_ok=True)
    conn = sqlite3.connect(DATABASE)
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS reservas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER NOT NULL,
            cancha TEXT NOT NULL,
            fecha TEXT NOT NULL,
            hora TEXT NOT NULL,
            notas TEXT NOT NULL DEFAULT '',
            FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
        );
        """
    )
    conn.commit()
    conn.close()


@app.route("/")
def index():
    init_db()
    db = get_db()
    reservas = db.execute(
        """
        SELECT r.id, r.usuario_id, r.cancha, r.fecha, r.hora, r.notas, u.username
        FROM reservas r
        JOIN usuarios u ON r.usuario_id = u.id
        ORDER BY r.fecha ASC, r.hora ASC
        """
    ).fetchall()
    return render_template(
        "index.html",
        reservas=reservas,
        canchas=CANCHAS,
        horas=HORAS,
        usuario_actual=session.get("username"),
        usuario_id=session.get("usuario_id"),
    )


def validar_reserva(cancha, fecha, hora, notas):
    """Valida campos obligatorios y longitud máxima de una reserva."""
    if cancha not in CANCHAS or not fecha or hora not in HORAS:
        return "Completa cancha, fecha y hora válidas."
    if len(notas) > 500:
        return "Las notas no pueden superar 500 caracteres."
    return None


@app.route("/registro", methods=["GET", "POST"])
def registro():
    init_db()
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password.strip():
            flash("Usuario y contraseña obligatorios.", "error")
            return render_template("registro.html"), 400
        if len(username) > 100 or len(password) > 200:
            flash("Los campos exceden la longitud máxima.", "error")
            return render_template("registro.html"), 400
        db = get_db()
        existente = db.execute(
            "SELECT id FROM usuarios WHERE username = ?", (username,)
        ).fetchone()
        if existente:
            flash("El nombre de usuario ya existe.", "error")
            return render_template("registro.html")
        password_hash = generate_password_hash(password)
        db.execute(
            "INSERT INTO usuarios (username, password) VALUES (?, ?)",
            (username, password_hash),
        )
        db.commit()
        flash("Usuario registrado. Ahora puedes iniciar sesión.", "ok")
        return redirect(url_for("login"))
    return render_template("registro.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    init_db()
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        db = get_db()
        usuario = db.execute(
            "SELECT id, username, password FROM usuarios WHERE username = ?",
            (username,),
        ).fetchone()
        if usuario is None or not check_password_hash(usuario["password"], password):
            flash("Credenciales inválidas.", "error")
            return render_template("login.html"), 401
        session["usuario_id"] = usuario["id"]
        session["username"] = usuario["username"]
        return redirect(url_for("index"))
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/reservas", methods=["POST"])
def crear_reserva():
    if "usuario_id" not in session:
        return redirect(url_for("login"))
    cancha = request.form.get("cancha", "").strip()
    fecha = request.form.get("fecha", "").strip()
    hora = request.form.get("hora", "").strip()
    notas = request.form.get("notas", "").strip()
    error = validar_reserva(cancha, fecha, hora, notas)
    if error:
        flash(error, "error")
        return redirect(url_for("index")), 400
    db = get_db()
    cruce = db.execute(
        "SELECT id FROM reservas WHERE cancha = ? AND fecha = ? AND hora = ?",
        (cancha, fecha, hora),
    ).fetchone()
    if cruce:
        flash("La cancha ya está reservada en ese horario.", "error")
        return redirect(url_for("index"))
    db.execute(
        "INSERT INTO reservas (usuario_id, cancha, fecha, hora, notas) VALUES (?, ?, ?, ?, ?)",
        (session["usuario_id"], cancha, fecha, hora, notas),
    )
    db.commit()
    flash("Reserva creada correctamente.", "ok")
    return redirect(url_for("index"))


@app.route("/reservas/<int:reserva_id>/editar", methods=["GET", "POST"])
def editar_reserva(reserva_id):
    if "usuario_id" not in session:
        return redirect(url_for("login"))
    db = get_db()
    reserva = db.execute("SELECT * FROM reservas WHERE id = ?", (reserva_id,)).fetchone()
    if reserva is None:
        return "Reserva no encontrada", 404
    if reserva["usuario_id"] != session["usuario_id"]:
        return "No autorizado", 403
    if request.method == "POST":
        cancha = request.form.get("cancha", "").strip()
        fecha = request.form.get("fecha", "").strip()
        hora = request.form.get("hora", "").strip()
        notas = request.form.get("notas", "").strip()
        error = validar_reserva(cancha, fecha, hora, notas)
        if error:
            flash(error, "error")
            return render_template("editar.html", reserva=reserva, canchas=CANCHAS, horas=HORAS), 400
        cruce = db.execute(
            "SELECT id FROM reservas WHERE cancha = ? AND fecha = ? AND hora = ? AND id != ?",
            (cancha, fecha, hora, reserva_id),
        ).fetchone()
        if cruce:
            flash("La cancha ya está reservada en ese horario.", "error")
            return render_template("editar.html", reserva=reserva, canchas=CANCHAS, horas=HORAS)
        db.execute(
            "UPDATE reservas SET cancha = ?, fecha = ?, hora = ?, notas = ? WHERE id = ?",
            (cancha, fecha, hora, notas, reserva_id),
        )
        db.commit()
        flash("Reserva actualizada.", "ok")
        return redirect(url_for("index"))
    return render_template("editar.html", reserva=reserva, canchas=CANCHAS, horas=HORAS)


@app.route("/reservas/<int:reserva_id>/eliminar", methods=["POST"])
def eliminar_reserva(reserva_id):
    if "usuario_id" not in session:
        return redirect(url_for("login"))
    db = get_db()
    reserva = db.execute(
        "SELECT id, usuario_id FROM reservas WHERE id = ?", (reserva_id,)
    ).fetchone()
    if reserva is None:
        return "Reserva no encontrada", 404
    if reserva["usuario_id"] != session["usuario_id"]:
        return "No autorizado", 403
    db.execute("DELETE FROM reservas WHERE id = ?", (reserva_id,))
    db.commit()
    flash("Reserva eliminada.", "ok")
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(debug=False)
