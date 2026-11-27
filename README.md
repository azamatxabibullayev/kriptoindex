# Kriptoindex

My first real-world commercial project, built for a client. The platform ran at kriptoindex.uz (2024–2025). The website is no longer active, so the source code has been made public with the client's permission.

## Features

- Video and text lessons
- Indicators
- Signals
- News
- Analyses
- Exchanges
- Books
- Fear & Greed Index
- Personal notes (CRUD)
- Registration, profile, and password reset via email
- Premium subscription plans (Free / Standard / Pro)
- Uzbek and Russian languages
- Separate mobile version

## Tech stack

- Python
- Django 5.1
- django-modeltranslation
- django-crontab
- SQLite
- Docker
- nginx
- Let's Encrypt (certbot)

## Screenshots

## Getting started

Create your environment file first:

```bash
cp .env.example .env
```

Then fill in the values in `.env`:

| Variable | Description |
| --- | --- |
| `SECRET_KEY` | Django secret key (required) |
| `DEBUG` | `True` or `False` (defaults to `False`) |
| `ALLOWED_HOSTS` | Comma-separated hosts, e.g. `localhost,127.0.0.1` |
| `EMAIL_HOST_USER` | SMTP username (Gmail) used for password reset emails |
| `EMAIL_HOST_PASSWORD` | SMTP password or app password |

### Run locally (pip)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

The site is available at http://127.0.0.1:8000/. Set `DEBUG=True` and `ALLOWED_HOSTS=localhost,127.0.0.1` in `.env` for local development.

### Run with Docker

```bash
docker compose up --build
```

The `web` service reads `.env` and listens on port 8000. The `nginx` and `certbot` services expect an nginx config and Let's Encrypt certificates on the host, so for local use you can start only the web service:

```bash
docker compose up --build web
```

For local use, `.env` must contain `DEBUG=True` and `ALLOWED_HOSTS=localhost,127.0.0.1`. With `DEBUG=False`, the development server does not serve static or media files, and requests to hosts not listed in `ALLOWED_HOSTS` are rejected.
