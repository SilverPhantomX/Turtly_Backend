# Turtly Backend

API REST para Turtly, una aplicación móvil de reservas que permite a los usuarios consultar establecimientos, servicios, disponibilidad de horarios y gestionar sus reservas.

## Tecnologías utilizadas

- Python
- FastAPI
- PostgreSQL
- SQLAlchemy
- Pydantic
- Alembic
- JWT
- Uvicorn

## 1. Requisitos previos

Instalar los siguientes programas:

- [Python](https://www.python.org/downloads/) — Versión de referencia: 3.14.5.
- [PostgreSQL](https://www.postgresql.org/download/windows/) — Versión de referencia: 19.
- [pgAdmin 4](https://www.pgadmin.org/download/) — Incluido en el instalador habitual de PostgreSQL para Windows.
- [Git](https://git-scm.com/downloads).
- [Visual Studio Code](https://code.visualstudio.com/).

Durante la instalación de PostgreSQL, configurar la contraseña del usuario `postgres` y mantener el puerto `5432`.

## 2. Configuración de PostgreSQL

Abrir pgAdmin y conectarse al servidor local de PostgreSQL.

Abrir Query Tool sobre la base de datos `postgres` y ejecutar la siguiente sentencia, reemplazando la contraseña por una propia:

```sql
CREATE ROLE turtly_backend LOGIN PASSWORD 'TU_CONTRASENA';
```

A continuación, ejecutar por separado:

```sql
CREATE DATABASE turtly_db;
```

### Importar la estructura

1. Seleccionar la base de datos `turtly_db`.
2. Abrir Query Tool.
3. Copiar y pegar el contenido de `sql/Turtly_Database.sql`.
4. Ejecutar presionando F5.

El archivo crea automáticamente las tablas, relaciones, restricciones, índices y permisos necesarios.

### Insertar datos de ejemplo

Copiar y pegar el contenido de `sql/Turtly_Datos_Ejemplo.sql` en Query Tool de `turtly_db` y ejecutar.

Este archivo contiene datos ficticios de la Academia de Artes Musicales UCT, incluyendo usuarios, salas, servicios, horarios y reservas.

## 3. Clonar el repositorio

```powershell
git clone URL_DEL_REPOSITORIO
```

```powershell
cd turtly-backend
```

Abrir la carpeta del proyecto en Visual Studio Code.

## 4. Crear el entorno virtual

```powershell
python -m venv .venv
```

Activar el entorno virtual:

```powershell
.\.venv\Scripts\Activate.ps1
```

Si PowerShell bloquea la activación, ejecutar:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Volver a ejecutar el comando de activación.

## 5. Instalar las dependencias

Actualizar pip:

```powershell
python -m pip install --upgrade pip
```

Instalar las dependencias del proyecto:

```powershell
python -m pip install -r requirements.txt
```

Comprobar la instalación:

```powershell
python -m pip check
```

## 6. Configurar las variables de entorno

Crear una copia del archivo `.env.example`:

```powershell
Copy-Item .env.example .env
```

Generar una clave JWT:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Abrir el archivo `.env` y verificar las siguientes variables:

```ini
APP_ENV=development

DB_HOST=localhost
DB_PORT=5432
DB_NAME=turtly_db
DB_USER=turtly_backend
DB_PASSWORD=TU_CONTRASENA

JWT_SECRET_KEY=TU_CLAVE_GENERADA
```

Reemplazar `DB_PASSWORD` por la contraseña asignada al usuario `turtly_backend` y `JWT_SECRET_KEY` por la clave generada anteriormente.

Conservar las demás variables incluidas en `.env.example`.

No compartir ni subir el archivo `.env` al repositorio.

## 7. Ejecutar el backend

Con el entorno virtual activado, ejecutar:

```powershell
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

La API estará disponible en:

- API: http://127.0.0.1:8000
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

Para detener el servidor, presionar `Ctrl + C`.

## 8. Conectar la aplicación móvil

Si la aplicación se ejecuta en el mismo computador que el backend, utilizar:

```python
API_URL = "http://127.0.0.1:8000"
```

Si se utiliza un dispositivo físico conectado a la misma red local, iniciar el backend mediante:

```powershell
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Obtener la dirección IP local del computador:

```powershell
ipconfig
```

Configurar la aplicación móvil utilizando la dirección IPv4 del computador y el puerto 8000.

Ejemplo:

```python
API_URL = "http://192.168.1.105:8000"
```

Puede ser necesario permitir el puerto 8000 en el firewall de Windows para redes privadas.

## 9. Estructura del proyecto

```text
turtly-backend/
├── config/
├── database/
├── dependencies/
├── middleware/
├── migrations/
├── models/
├── routers/
├── schemas/
├── services/
├── workers/
├── scripts/
├── sql/
│   ├── Turtly_Database.sql
│   └── Turtly_Datos_Ejemplo.sql
├── tests/
├── .env.example
├── .gitignore
├── alembic.ini
├── main.py
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## 10. Iniciar el backend nuevamente

Después de completar la instalación inicial, solamente será necesario activar el entorno virtual:

```powershell
.\.venv\Scripts\Activate.ps1
```

E iniciar el servidor:

```powershell
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

No es necesario volver a crear la base de datos ni instalar las dependencias cada vez que se inicia el proyecto.

## Estado del proyecto

Turtly se encuentra en desarrollo como proyecto universitario. Actualmente, el backend permite:

- Registro y autenticación de usuarios.
- Gestión de sesiones.
- Gestión de establecimientos.
- Gestión de servicios y recursos.
- Gestión de horarios y disponibilidad.
- Creación y cancelación de reservas.
- Historial de reservas.
- Generación y verificación de códigos de acceso.
- Administración de establecimientos y personal.

La configuración descrita está destinada al desarrollo local, no a un entorno de producción público.