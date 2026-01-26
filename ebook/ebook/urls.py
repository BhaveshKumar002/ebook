"""
URL configuration for ebook project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.contrib import admin
from django.urls import path, include, re_path
from django.shortcuts import render
from django.views.static import serve
from django.contrib.staticfiles.views import serve as static_serve
from django.contrib.auth.decorators import user_passes_test

# Restrict Django Admin access to Superusers only
admin.site.login = user_passes_test(lambda u: u.is_active and u.is_superuser)(admin.site.login)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('auth/', include('users.urls')),
    path('', include('books.urls')),
    path('subscriptions/', include('subscriptions.urls')),
    path('transactions/', include('transactions.urls')),
    path('dashboard/', include('admin_dashboard.urls')),
    path('test-404/', lambda request: render(request, '404.html')),
]

from django.conf import settings
from django.conf.urls.static import static

urlpatterns += [
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
    re_path(r'^static/(?P<path>.*)$', static_serve, {'insecure': True}),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler404 = 'ebook.views.custom_page_not_found_view'
