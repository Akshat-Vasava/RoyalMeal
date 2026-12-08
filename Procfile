web: python manage.py migrate --noinput && python manage.py collectstatic --noinput && gunicorn royal_meal1.wsgi:application --bind 0.0.0.0:${PORT:-8000}
