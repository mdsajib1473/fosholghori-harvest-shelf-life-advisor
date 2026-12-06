#!/usr/bin/env bash
# Render build: install, Tailwind build, collectstatic, migrate, cache table, seed.
set -o errexit

pip install -r requirements.txt
npm ci
npm run build:css
python manage.py collectstatic --no-input
# Schema changes go over the direct (unpooled) Neon connection.
DIRECT_URL="${DATABASE_URL_UNPOOLED:-$DATABASE_URL}"
DATABASE_URL="$DIRECT_URL" python manage.py migrate --no-input
DATABASE_URL="$DIRECT_URL" python manage.py createcachetable
python manage.py seed_reference
