import random
import sqlite3

from app import DATABASE, app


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
