from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('book/<int:book_id>/', views.book_detail, name='book_detail'),
    path('read/<int:book_id>/', views.read_book, name='read_book'),
    path('rate/<int:book_id>/', views.rate_book, name='rate_book'),
    path('search/', views.search, name='search'),
    path('categories/', views.category_list, name='category_list'),
    path('list/<str:list_type>/', views.book_list, name='book_list'),
    path('category/<str:category_name>/', views.book_list, {'list_type': 'category'}, name='category_books'),
]
