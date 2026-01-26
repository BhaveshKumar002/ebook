
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ebook.settings')
django.setup()

from django.test import Client
from users.models import User
from django.urls import reverse

def test_promotion():
    # 1. Setup users
    superuser_name = 'supertest'
    superuser_pass = 'pass123'
    if not User.objects.filter(username=superuser_name).exists():
        User.objects.create_superuser(superuser_name, 'super@test.com', superuser_pass)
    else:
        u = User.objects.get(username=superuser_name)
        u.set_password(superuser_pass)
        u.is_superuser = True
        u.is_staff = True
        u.save()

    normal_user_name = 'normaltest'
    if not User.objects.filter(username=normal_user_name).exists():
        normal_user = User.objects.create_user(normal_user_name, 'normal@test.com', 'pass123')
    else:
        normal_user = User.objects.get(username=normal_user_name)
        normal_user.is_staff = False
        normal_user.save()
    
    print(f"Initial State: {normal_user.username} is_staff={normal_user.is_staff}")

    # 2. Login as superuser
    c = Client()
    login_success = c.login(username=superuser_name, password=superuser_pass)
    print(f"Login success: {login_success}")

    # 3. Try to promote
    url = reverse('promote_to_admin', args=[normal_user.id])
    print(f"POSTing to {url}")
    response = c.post(url)
    
    print(f"Response status: {response.status_code}")
    if response.status_code == 302:
        print(f"Redirected to: {response.url}")

    # 4. Verify
    normal_user.refresh_from_db()
    print(f"Final State: {normal_user.username} is_staff={normal_user.is_staff}")

if __name__ == '__main__':
    test_promotion()
