
import os
import django
import sys
from django.db import IntegrityError

sys.path.append(os.getcwd())
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ebook.settings')
django.setup()

from django.contrib.auth import get_user_model

User = get_user_model()
username = 'admin'
email = 'admin@example.com'
password = 'admin123'

try:
    if not User.objects.filter(username=username).exists():
        # Check if email is taken
        if User.objects.filter(email=email).exists():
            print(f"User with email {email} already exists. Using admin_new@example.com")
            email = 'admin_new@example.com'
        
        print(f"Creating superuser {username}...")
        User.objects.create_superuser(username, email, password)
        print("Superuser created successfully.")
    else:
        print(f"Superuser '{username}' already exists.")
        u = User.objects.get(username=username)
        u.set_password(password)
        u.is_staff = True
        u.is_superuser = True
        u.save()
        print(f"Updated password for existing user '{username}' to '{password}'")

    print("--- Credentials ---")
    print(f"Username: {username}")
    print(f"Password: {password}")
    print(f"Email: {email}")

except Exception as e:
    print(f"Error creating/updating user: {e}")
