import random
import sqlite3

from app import DATABASE, HORAS, app


def test_contrasena_se_guarda_con_hash():
    cliente = app.test_client()
    usuario = f"prueba_{random.randint(10000, 99999)}"
    clave = "ClavePrueba123*"

    respuesta = cliente.post(
        "/registro",
        data={"username": usuario, "password": clave},
        follow_redirects=True,
    )
    assert respuesta.status_code == 200

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    fila = conn.execute(
        "SELECT password FROM usuarios WHERE username = ?", (usuario,)
    ).fetchone()
    conn.close()

    assert fila is not None
    assert fila["password"] != clave


def test_control_de_acceso_en_reservas():
    sufijo = random.randint(10000, 99999)
    usuario_a = f"usuario_a_{sufijo}"
    usuario_b = f"usuario_b_{sufijo}"
    clave = "ClavePrueba123*"
    fecha = f"{random.randint(2030, 2090)}-{random.randint(1, 12):02d}-{random.randint(1, 28):02d}"
    hora = random.choice(HORAS)

    cliente_a = app.test_client()
    cliente_a.post("/registro", data={"username": usuario_a, "password": clave})
    cliente_a.post("/login", data={"username": usuario_a, "password": clave})
    cliente_a.post(
        "/reservas",
        data={
            "cancha": "Cancha Sintética 1",
            "fecha": fecha,
            "hora": hora,
            "notas": f"Original {sufijo}",
        },
        follow_redirects=True,
    )

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    reserva = conn.execute(
        "SELECT id, notas FROM reservas WHERE notas = ?", (f"Original {sufijo}",)
    ).fetchone()
    conn.close()
    assert reserva is not None

    cliente_b = app.test_client()
    cliente_b.post("/registro", data={"username": usuario_b, "password": clave})
    cliente_b.post("/login", data={"username": usuario_b, "password": clave})

    resp_editar = cliente_b.get(f"/reservas/{reserva['id']}/editar")
    assert resp_editar.status_code in (403, 404)

    resp_eliminar = cliente_b.post(f"/reservas/{reserva['id']}/eliminar")
    assert resp_eliminar.status_code in (403, 404)

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    despues = conn.execute(
        "SELECT id, notas FROM reservas WHERE id = ?", (reserva["id"],)
    ).fetchone()
    conn.close()
    assert despues is not None
    assert despues["notas"] == f"Original {sufijo}"


def test_validacion_de_entradas():
    sufijo = random.randint(10000, 99999)
    cliente = app.test_client()

    conn = sqlite3.connect(DATABASE)
    usuarios_antes = conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
    conn.close()

    resp_vacio = cliente.post(
        "/registro",
        data={"username": "   ", "password": "ClavePrueba123*"},
        follow_redirects=True,
    )
    assert resp_vacio.status_code in (200, 400)

    conn = sqlite3.connect(DATABASE)
    usuarios_despues = conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
    conn.close()
    assert usuarios_despues == usuarios_antes

    usuario = f"val_{sufijo}"
    cliente.post("/registro", data={"username": usuario, "password": "ClavePrueba123*"})
    cliente.post("/login", data={"username": usuario, "password": "ClavePrueba123*"})

    conn = sqlite3.connect(DATABASE)
    reservas_antes = conn.execute("SELECT COUNT(*) FROM reservas").fetchone()[0]
    conn.close()

    resp_largo = cliente.post(
        "/reservas",
        data={
            "cancha": "Cancha Sintética 1",
            "fecha": f"{random.randint(2030, 2090)}-05-10",
            "hora": random.choice(HORAS),
            "notas": "x" * 600,
        },
        follow_redirects=True,
    )
    assert resp_largo.status_code in (200, 400)

    conn = sqlite3.connect(DATABASE)
    reservas_despues = conn.execute("SELECT COUNT(*) FROM reservas").fetchone()[0]
    conn.close()
    assert reservas_despues == reservas_antes
