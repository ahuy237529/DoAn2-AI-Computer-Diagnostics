#!/usr/bin/env bash

set -e

python -m pip install -r requirements-render.txt

python manage.py collectstatic --noinput --settings=config.settings_render