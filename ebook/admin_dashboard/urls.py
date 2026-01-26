from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard_home, name='dashboard_home'),
    path('chart-data/', views.dashboard_chart_data, name='dashboard_chart_data'), # API for charts
    path('live-active-users/', views.live_active_users_data, name='live_active_users_data'), # API for live active users
    path('users/', views.user_list, name='dashboard_users'),
    path('admins/', views.admin_list, name='dashboard_admins'),  # Staff who are NOT superusers
    path('super-admins/', views.super_admin_list, name='dashboard_super_admins'), # Superusers only
    path('users/<int:user_id>/ban/', views.user_ban_form, name='user_ban_form'),
    path('users/<int:user_id>/promote/', views.promote_to_admin, name='promote_to_admin'), # Promote
    path('admins/<int:user_id>/demote/', views.demote_admin, name='demote_admin'), # Demote
    path('books/', views.book_list, name='dashboard_books'),
    path('books/add/', views.book_create, name='book_create'),
    path('books/<int:book_id>/toggle/', views.book_toggle_active, name='book_toggle_active'),
    path('books/<int:book_id>/edit/', views.book_edit, name='book_edit'),
    path('books/bulk/activate-all/', views.activate_all_books, name='activate_all_books'),
    path('books/bulk/delist-all/', views.delist_all_books, name='delist_all_books'),
    path('books/bulk/toggle-all/', views.toggle_all_books, name='toggle_all_books'),
    path('subscriptions/', views.subscription_list, name='dashboard_subscriptions'),
    path('subscriptions/add/', views.subscription_create, name='subscription_create'),
    path('subscriptions/<int:plan_id>/edit/', views.subscription_edit, name='subscription_edit'),
    path('subscriptions/<int:plan_id>/toggle/', views.subscription_toggle_active, name='subscription_toggle_active'),
    path('subscriptions/<int:plan_id>/delete/', views.subscription_delete, name='subscription_delete'),
    path('subscribers/active/', views.active_subscribers, name='active_subscribers'),
    path('comments/<int:comment_id>/delete/', views.delete_comment, name='delete_comment'),
    path('notifications/', views.notification_center, name='notification_center'),
    path('notifications/create/', views.create_custom_notification, name='create_custom_notification'),
    path('notifications/<int:notification_id>/delete/', views.delete_notification, name='delete_notification'),
    path('ban-appeals/', views.ban_appeals, name='ban_appeals'),
    path('appeal/<int:appeal_id>/<str:action>/', views.review_appeal, name='review_appeal'),
]
