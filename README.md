# Backend-orphan

Django project for orphanage management.

Run the project:

```powershell
& "venv\Scripts\Activate.ps1"
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Media files are stored in `media/` and served in development when `DEBUG=True`.

## Cross-origin requests

The frontend (React) may run on a separate port (e.g. `localhost:3000`).
Install `django-cors-headers` and add it to `INSTALLED_APPS` / `MIDDLEWARE` as shown in `settings.py`.
During development `CORS_ALLOW_ALL_ORIGINS = True` is set in the project.

## Sample data

Several management commands assist with populating the database for local testing:

- `python manage.py populate_notifications` – creates a few example notifications for every user.
- `python manage.py check_overdue_visits` – generates notifications for any overdue follow-up visits.

Run these commands after migrations (and after creating a superuser) when you need content to drive the frontend UI.
