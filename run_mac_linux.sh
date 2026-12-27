#!/bin/sh
set -e
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate
python -m pip install -q -r requirements.txt
python manage.py migrate
python manage.py seed_demo --if-empty
echo "Open http://127.0.0.1:8000/"
python manage.py runserver
