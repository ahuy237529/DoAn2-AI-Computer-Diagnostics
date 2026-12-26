#!/usr/bin/env bash

set -e

export DJANGO_SETTINGS_MODULE=config.settings_render

python manage.py migrate --noinput

python manage.py sync_knowledge

exec gunicorn config.wsgi:application \
    --bind "0.0.0.0:$PORT" \
    --workers 1 \
    --threads 2 \
    --timeout 120