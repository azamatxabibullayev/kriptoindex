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
- Premium subscription plans (Free / Standard / Pro) with per-plan access to lessons, indicators, books, and analyses
- Scheduled jobs that expire subscriptions and clean up old analyses
- Uzbek and Russian languages
- Separate mobile version

## Tech stack

- Python
- Django 5.1
- django-modeltranslation
- django-crontab
- SQLite
- gunicorn
- WhiteNoise
- Docker
- nginx
- Let's Encrypt (certbot)

## Screenshots

### Home page (desktop)
<img width="100%" alt="Home page" src="https://github.com/user-attachments/assets/06a07ea3-c732-44ff-be1e-7f3e3878d5d4" />

### Mobile version
<p align="center">
  <img width="300" alt="Mobile version" src="https://github.com/user-attachments/assets/16ea7d7d-f833-4d6d-bef6-b3feb277a078" />
</p>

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
| `CSRF_TRUSTED_ORIGINS` | Comma-separated origins for production, e.g. `https://example.com` |
| `SECURE_SSL_REDIRECT` | `True` (default) or `False`; only used when `DEBUG=False` |
| `EMAIL_HOST_USER` | SMTP username (Gmail) used for password reset emails |
| `EMAIL_HOST_PASSWORD` | SMTP password or app password |
| `DEFAULT_FROM_EMAIL` | Sender address for emails (defaults to `EMAIL_HOST_USER`) |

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

The `web` service reads `.env`, applies migrations, and serves the app with gunicorn on port 8000. The `nginx` and `certbot` services expect an nginx config and Let's Encrypt certificates on the host, so for local use you can start only the web service:

```bash
docker compose up --build web
```

For local use, `.env` must contain `DEBUG=True` and `ALLOWED_HOSTS=localhost,127.0.0.1`. Static files, including the admin's, are collected on start and served by WhiteNoise, so no nginx is needed for them. Outside Docker, run `python manage.py collectstatic` before starting gunicorn.

With `DEBUG=False`, the app enforces HTTPS: it redirects HTTP to HTTPS, uses secure cookies, and sends HSTS headers. It expects a reverse proxy that terminates TLS and sets `X-Forwarded-Proto`. If the proxy already handles the redirect, set `SECURE_SSL_REDIRECT=False`.

### Scheduled jobs

On a host with cron, register the jobs defined in `CRONJOBS`:

```bash
python manage.py crontab add
```

- `check_subscriptions` (hourly) removes expired subscriptions.
- `delete_old_analyses` (daily) deletes analyses older than 120 hours.

### Run the tests

```bash
python manage.py test
```

## Known limitations

- Mobile views and templates are duplicated from the desktop ones; they would be merged into responsive templates in a rewrite.
- Registration has no email verification.
- Uploaded media files are served publicly; only the pages are access-controlled.
- Scheduled jobs (django-crontab) require cron on the host and do not run inside the Docker image.
