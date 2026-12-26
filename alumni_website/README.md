# Alumni Module
    pip install -r requirements.txt
    python manage.py makemigrations alumni
    python manage.py migrate
    python manage.py createsuperuser   # the verifying admin
    python manage.py runserver
Admin signs in to reach Verification. Add events at /django-admin/.
Production: set DJANGO_DEBUG=0, DJANGO_SECRET_KEY, DJANGO_HOSTS; serve static files via the web server; use HTTPS.
