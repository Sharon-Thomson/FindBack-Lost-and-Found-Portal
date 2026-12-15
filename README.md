# Lost & Found Portal

A Django + SQLite full-stack application for reporting lost/found items and helping owners reconnect with belongings.

## Features
- Registration, login and logout using Django authentication
- User and Admin roles (Django staff/superuser accounts are administrators)
- Public item listing, search and category/status filters
- Lost/found item submission with image upload
- Owners can edit/delete their own reports; administrators can manage all reports
- Claim requests with owner/admin review and status tracking
- Django messages, server-side validation, responsive Bootstrap UI
- Two Django apps: `accounts` and `items`

## Run locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py makemigrations accounts items
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
Open http://127.0.0.1:8000/

Admin dashboard: log in with a staff/superuser account, then open `/manage/` or use the Admin dashboard link. The standard Django admin remains available at `/admin/`.
Uploaded images are stored in `media/`. SQLite database is `db.sqlite3` (created after migrations).

## Project structure
- `accounts`: registration and profile role support
- `items`: lost/found reports and claim requests
- `portal_project`: project settings and root URL configuration
