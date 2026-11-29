# Kriptoindex

## About

My first real-world commercial project, built for a client. The platform ran at kriptoindex.uz (2024–2025). The website is no longer active, so the source code has been made public with the client's permission.

- Video and text lessons, indicators, signals, news, analyses, exchanges, and books
- Fear & Greed Index
- Personal notes (create, edit, delete)
- Registration, profile, and password reset via email
- Free / Standard / Pro subscription plans with per-plan access to content
- Uzbek and Russian languages
- Separate mobile version

**Tech stack:** Python, Django 5.1, django-modeltranslation, django-crontab, SQLite, gunicorn, WhiteNoise, Docker, nginx, Let's Encrypt (certbot)

## Screenshots

### Home page (desktop)
<img width="100%" alt="Home page" src="https://github.com/user-attachments/assets/06a07ea3-c732-44ff-be1e-7f3e3878d5d4" />

### Mobile version
<p align="center">
  <img width="300" alt="Mobile version" src="https://github.com/user-attachments/assets/16ea7d7d-f833-4d6d-bef6-b3feb277a078" />
</p>

## How to run

### Locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env`: set `SECRET_KEY` (generate one with `python -c "import secrets; print(secrets.token_urlsafe(50))"`), `DEBUG=True`, and `ALLOWED_HOSTS=localhost,127.0.0.1`. The email settings are only needed for password reset emails.

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/ (admin panel: http://127.0.0.1:8000/admin/).

### Docker

Prepare `.env` as above, then:

```bash
docker compose up --build web
```

The site is served by gunicorn at http://127.0.0.1:8000/. In a second terminal, create an admin user:

```bash
docker compose exec web python manage.py createsuperuser
```

The `nginx` and `certbot` services in `docker-compose.yml` are for production and need a host nginx config and Let's Encrypt certificates, so start only `web` locally.
