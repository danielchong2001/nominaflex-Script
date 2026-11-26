#!/bin/bash
# Se ejecuta UNA sola vez, cuando el volumen de webapp-db está vacío.
# Crea la tabla de usuarios y el primer administrador. La contraseña se guarda
# como hash bcrypt (factor 12) generado por pgcrypto; nunca queda en texto plano en la base.
set -euo pipefail

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  -v admin_user="$ADMIN_USERNAME" \
  -v admin_name="${ADMIN_FULL_NAME:-Administrador de RR. HH.}" \
  -v admin_pass="$ADMIN_PASSWORD" <<'SQL'
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS users (
    id            SERIAL PRIMARY KEY,
    username      VARCHAR(30)  NOT NULL UNIQUE,
    full_name     VARCHAR(100) NOT NULL,
    password_hash VARCHAR(60)  NOT NULL,
    level         VARCHAR(15)  NOT NULL DEFAULT 'operador',
    is_active     BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at    TIMESTAMPTZ  DEFAULT now()
);

INSERT INTO users (username, full_name, password_hash, level, is_active)
VALUES (:'admin_user', :'admin_name', crypt(:'admin_pass', gen_salt('bf', 12)), 'administrador', TRUE)
ON CONFLICT (username) DO NOTHING;
SQL
