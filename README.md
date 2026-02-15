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