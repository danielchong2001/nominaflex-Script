# NominaFlex · Despliegue (nominaflex-Script)

Scripts de despliegue de NominaFlex, sistema web de planilla y recursos humanos.
Levanta **4 contenedores** con un solo `docker-compose.yml`:

| Contenedor | Función | Puerto |
|---|---|---|
| `webapp` | Interfaz web (Flask + Gunicorn) | **80** (único publicado) |
| `webapp-db` | PostgreSQL con los usuarios (contraseñas en hash bcrypt) | interno |
| `api-service` | API REST (FastAPI + Uvicorn) | 8000 interno |
| `api-db` | PostgreSQL con empleados y marcaciones | interno |

Redes: `webapp` solo ve `webapp-db` y `api-service`; solo `api-service` ve `api-db`. Las redes de datos son internas.

## Repositorios

| Repositorio | Contenido |
|---|---|
| `nominaflex-webapp-` | Código de la WebApp |
| `nominaflex-api` | Código de la API |
| `nominaflex-Script` (este) | `docker-compose.yml`, `.env.example` y script de inicialización |

## Requisitos

Docker Engine con Docker Compose v2 y `git`.

## Puesta en marcha

Los tres repositorios deben quedar **en la misma carpeta**, porque el compose construye las imágenes con `../nominaflex-api` y `../nominaflex-webapp-`.

```bash
mkdir nominaflex && cd nominaflex
git clone <URL de nominaflex-api>
git clone <URL de nominaflex-webapp->
git clone <URL de nominaflex-Script>
cd nominaflex-Script

cp .env.example .env        # en Windows PowerShell: Copy-Item .env.example .env
# Edite .env y cambie TODAS las contraseñas y secretos

docker compose up -d --build
docker compose ps           # los 4 servicios deben quedar "healthy"/"running"
```

Abra <http://localhost> e inicie sesión con `ADMIN_USERNAME` / `ADMIN_PASSWORD` del `.env`.

## Primer administrador

El script `initdb/webapp-db/01-init-admin.sh` crea la tabla `users` y el primer administrador la **primera vez** que arranca `webapp-db` (volumen vacío). La contraseña se guarda como hash bcrypt (factor 12); no queda en texto plano en la base.
Si cambia `ADMIN_*` después, no tiene efecto: el script solo corre con el volumen vacío.

Las cuentas nuevas creadas desde `/register` quedan **inactivas** hasta que un administrador las active en *Usuarios*.

## Operación

```bash
docker compose logs -f api-service     # ver registros
docker compose down                    # detener (conserva los datos)
docker compose down -v                 # detener y BORRAR datos (reinicia el administrador)
```

## Notas de seguridad

- `.env` está en `.gitignore`; nunca lo suba a GitHub.
- La API no publica puertos: solo la WebApp es accesible desde fuera.
- Use contraseñas de base de datos con letras y números (van dentro de una URL de conexión).
- Para producción real: coloque un proxy HTTPS delante del puerto 80.
