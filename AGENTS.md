# AGENTS.md

## Proyecto
Aplicación web para reservar canchas deportivas por hora con registro e inicio de sesión.
Valida que no existan reservas cruzadas en la misma cancha, fecha y hora.

## Stack
- Framework: Flask 3.1.3
- Base de datos: SQLite (instance/reservas.sqlite3)
- Librerías: python-dotenv, pytest, ruff, pre-commit

## Comandos
- Instalar: pip install -r requirements.txt
- Ejecutar: python app.py
- Pruebas: python -m pytest -v
- Estilo: ruff check .

## Estructura
- app.py: aplicación Flask, rutas, sesiones y conexión SQLite
- templates/: plantillas HTML (base, index, login, registro, editar)
- static/styles.css: estilos CSS de la aplicación
- requirements.txt: dependencias de producción
- README.md: guía rápida de instalación y uso
- .env.example: plantilla de variables de entorno
- .gitignore: exclusiones de Git (.venv, .env, bases SQLite)

## Qué no hacer
- No modificar las pruebas para que pasen.
- No escribir claves ni secretos en el código.
- No instalar dependencias sin explicar para qué.
- No hacer commit ni push.

## Lecciones aprendidas
- Las contraseñas se guardan siempre con hash (`generate_password_hash` / `check_password_hash`), nunca en texto plano.
- Antes de mostrar, editar o eliminar un registro, el servidor verifica que pertenece al usuario de la sesión.
- Todos los formularios validan en el servidor campos obligatorios y longitud máxima (<= 500 caracteres en notas).
