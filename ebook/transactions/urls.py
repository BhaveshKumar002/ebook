from django.urls import path
from . import views

urlpatterns = [
    path('purchase/<int:book_id>/', views.purchase_book, name='purchase_book'),
    path('api/process-payment/', views.process_payment_api, name='process_payment_api'),
    path('api/record-reading-time/', views.record_reading_time, name='record_reading_time'),
    path('rate/<int:book_id>/', views.rate_book, name='rate_book'),
]
