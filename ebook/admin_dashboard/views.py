from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.db.models.functions import Lower
from django.core.paginator import Paginator
from .forms import BookForm, SubscriptionPlanForm
from django.utils import timezone
from datetime import timedelta

from django.http import JsonResponse
from django.db.models import Count, Q
from django.db.models.functions import TruncDay, TruncWeek, TruncMonth, TruncYear
from subscriptions.models import Subscription
from datetime import timedelta, datetime
from .models import BanAppeal, AdminNotification

User = get_user_model()

@staff_member_required
def ban_appeals(request):
    """View to list ban appeals with status filtering and pagination."""
    # Get status from query param, default to 'pending'
    status = request.GET.get('status', 'pending')
    
    # Validate status
    valid_statuses = ['pending', 'approved', 'rejected']
    if status not in valid_statuses:
        status = 'pending'
    
    # Fetch appeals
    appeals_list = BanAppeal.objects.filter(status=status).select_related('user', 'reviewed_by').order_by('-created_at')
    
    # Pagination
    paginator = Paginator(appeals_list, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Counts for tabs
    counts = {
        'pending': BanAppeal.objects.filter(status='pending').count(),
        'approved': BanAppeal.objects.filter(status='approved').count(),
        'rejected': BanAppeal.objects.filter(status='rejected').count(),
    }
    
    return render(request, 'admin_dashboard/ban_appeals.html', {
        'appeals': page_obj,
        'current_status': status,
        'counts': counts
    })

@staff_member_required
def notification_center(request):
    """View to list system notifications and allow Super Admin to post messages."""
    
    # Update last read timestamp in session
    request.session['last_notification_read'] = timezone.now().isoformat()
    request.session.modified = True
    
    notifications = AdminNotification.objects.all()
    
    return render(request, 'admin_dashboard/notifications.html', {
        'notifications': notifications
    })

@user_passes_test(lambda u: u.is_superuser)
def create_custom_notification(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        message = request.POST.get('message')
        notification_type = request.POST.get('type', 'alert')
        
        if title and message:
            AdminNotification.objects.create(
                title=title,
                message=message,
                notification_type=notification_type,
                created_by=request.user
            )
            messages.success(request, "Notification broadcasted successfully.")
        else:
            messages.error(request, "Title and message are required.")
    return redirect('notification_center')

@user_passes_test(lambda u: u.is_superuser)
def delete_notification(request, notification_id):
    if request.method == 'POST':
        notification = get_object_or_404(AdminNotification, id=notification_id)
        notification.delete()
        messages.success(request, "Notification deleted successfully.")
    return redirect('notification_center')

@staff_member_required
def review_appeal(request, appeal_id, action):
    """View to approve or reject a ban appeal."""
    appeal = get_object_or_404(BanAppeal, id=appeal_id)
    
    if request.method == 'POST':
        # Map action verb to status adjective
        new_status = 'approved' if action == 'approve' else 'rejected'
        
        appeal.status = new_status
        appeal.reviewed_at = timezone.now()
        appeal.reviewed_by = request.user
        appeal.save()
        
        if action == 'approve':
            # Unban user
            user = appeal.user
            user.is_banned = False
            user.banned_until = None
            user.ban_reason = None
            user.is_active = True
            user.save()
            messages.success(request, f'Appeal approved for {user.username}. User has been unbanned.')
        else:
            messages.info(request, f'Appeal rejected for {appeal.user.username}. Ban remains active.')
            
    return redirect('ban_appeals')

@staff_member_required
def dashboard_home(request):
    # 1. Active Users (Last 10 Seconds)
    now = timezone.now()
    active_threshold = now - timedelta(seconds=10)
    active_users_count = User.objects.filter(last_seen__gte=active_threshold).count()

    # 2. Total Users (Combined)
    total_users_count = User.objects.count()

    # 3. Total Books
    total_books_count = Book.objects.count()

    # 4. Total Subscriptions (Lifetime)
    total_subs_count = Subscription.objects.count()
    
    # Active Subscriptions (Current)
    active_subs_count = Subscription.objects.filter(is_active=True, end_date__gte=now.date()).count()

    context = {
        'active_users_count': active_users_count,
        'total_users_count': total_users_count,
        'total_books_count': total_books_count,
        'active_subs_count': active_subs_count,
        'total_subs_count': total_subs_count,
    }
    return render(request, 'admin_dashboard/dashboard_home.html', context)

@staff_member_required
def dashboard_chart_data(request):
    """
    Returns JSON data for charts with accurate time-series data.
    Query params:
    - 'time_range': '1d', '7d', '1m', '1y', 'max'
    - 'metric': 'total_users', 'books', 'subscriptions', or None (returns all)
    """
    from django.db.models.functions import TruncHour
    from datetime import datetime, timedelta
    from collections import defaultdict
    
    time_range = request.GET.get('time_range', '7d')
    metric = request.GET.get('metric')
    now = timezone.now()
    
    # Helper function to fill missing periods with zeros
    def fill_missing_periods(data_dict, all_periods, date_format):
        """Fill missing periods with zero counts"""
        labels = []
        data = []
        for period in all_periods:
            period_key = period.strftime(date_format) if hasattr(period, 'strftime') else str(period)
            labels.append(period_key)
            data.append(data_dict.get(period_key, 0))
        return {'labels': labels, 'data': data}
    
    response_data = {}
    
    # ========== TOTAL USERS (Cumulative) ==========
    if not metric or metric == 'total_users':
        if time_range == '1d':
            # Last 24 hours, hourly
            start_date = now - timedelta(hours=24)
            
            # Get hourly new user counts
            hourly_users = User.objects.filter(date_joined__gte=start_date)\
                .annotate(hour=TruncHour('date_joined'))\
                .values('hour')\
                .annotate(count=Count('id'))\
                .order_by('hour')
            
            # Create dict for quick lookup
            user_dict = {entry['hour'].strftime('%Y-%m-%d %H:00'): entry['count'] for entry in hourly_users}
            
            # Generate all 24 hours
            all_hours = [now - timedelta(hours=23-i) for i in range(24)]
            base_count = User.objects.filter(date_joined__lt=start_date).count()
            
            labels = []
            data = []
            running_total = base_count
            
            for hour in all_hours:
                hour_key = hour.strftime('%Y-%m-%d %H:00')
                running_total += user_dict.get(hour_key, 0)
                labels.append(hour.strftime('%H:00'))
                data.append(running_total)
            
            response_data['total_users'] = {'labels': labels, 'data': data}
            
        elif time_range == '7d':
            # Last 7 days, daily
            start_date = (now - timedelta(days=7)).replace(hour=0, minute=0, second=0, microsecond=0)
            
            daily_users = User.objects.filter(date_joined__gte=start_date)\
                .annotate(day=TruncDay('date_joined'))\
                .values('day')\
                .annotate(count=Count('id'))\
                .order_by('day')
            
            user_dict = {entry['day'].strftime('%Y-%m-%d'): entry['count'] for entry in daily_users}
            
            all_days = [(now - timedelta(days=6-i)).replace(hour=0, minute=0, second=0, microsecond=0) for i in range(7)]
            base_count = User.objects.filter(date_joined__lt=start_date).count()
            
            labels = []
            data = []
            running_total = base_count
            
            for day in all_days:
                day_key = day.strftime('%Y-%m-%d')
                running_total += user_dict.get(day_key, 0)
                labels.append(day.strftime('%b %d'))
                data.append(running_total)
            
            response_data['total_users'] = {'labels': labels, 'data': data}
            
        elif time_range == '1m':
            # Last 30 days, daily
            start_date = (now - timedelta(days=30)).replace(hour=0, minute=0, second=0, microsecond=0)
            
            daily_users = User.objects.filter(date_joined__gte=start_date)\
                .annotate(day=TruncDay('date_joined'))\
                .values('day')\
                .annotate(count=Count('id'))\
                .order_by('day')
            
            user_dict = {entry['day'].strftime('%Y-%m-%d'): entry['count'] for entry in daily_users}
            
            all_days = [(now - timedelta(days=29-i)).replace(hour=0, minute=0, second=0, microsecond=0) for i in range(30)]
            base_count = User.objects.filter(date_joined__lt=start_date).count()
            
            labels = []
            data = []
            running_total = base_count
            
            for day in all_days:
                day_key = day.strftime('%Y-%m-%d')
                running_total += user_dict.get(day_key, 0)
                labels.append(day.strftime('%b %d'))
                data.append(running_total)
            
            response_data['total_users'] = {'labels': labels, 'data': data}
            
        elif time_range == '1y':
            # Last 12 months, monthly
            start_date = now - timedelta(days=365)
            
            monthly_users = User.objects.filter(date_joined__gte=start_date)\
                .annotate(month=TruncMonth('date_joined'))\
                .values('month')\
                .annotate(count=Count('id'))\
                .order_by('month')
            
            user_dict = {entry['month'].strftime('%Y-%m'): entry['count'] for entry in monthly_users}
            
            # Generate last 12 months
            all_months = []
            for i in range(12):
                month_date = now - timedelta(days=(11-i)*30)
                # Get first day of that month
                month_start = month_date.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
                all_months.append(month_start)
            
            base_count = User.objects.filter(date_joined__lt=all_months[0]).count()
            
            labels = []
            data = []
            running_total = base_count
            
            for month in all_months:
                month_key = month.strftime('%Y-%m')
                running_total += user_dict.get(month_key, 0)
                labels.append(month.strftime('%b %Y'))
                data.append(running_total)
            
            response_data['total_users'] = {'labels': labels, 'data': data}
            
        else:  # max
            # All time data - use monthly aggregation
            earliest_user = User.objects.order_by('date_joined').first()
            if earliest_user:
                start_date = earliest_user.date_joined.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            else:
                start_date = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            
            monthly_users = User.objects.filter(date_joined__gte=start_date)\
                .annotate(month=TruncMonth('date_joined'))\
                .values('month')\
                .annotate(count=Count('id'))\
                .order_by('month')
            
            user_dict = {entry['month'].strftime('%Y-%m'): entry['count'] for entry in monthly_users}
            
            # Generate all months from start to now
            all_months = []
            current = start_date
            while current <= now:
                all_months.append(current)
                # Move to next month
                if current.month == 12:
                    current = current.replace(year=current.year + 1, month=1)
                else:
                    current = current.replace(month=current.month + 1)
            
            labels = []
            data = []
            running_total = 0
            
            for month in all_months:
                month_key = month.strftime('%Y-%m')
                running_total += user_dict.get(month_key, 0)
                labels.append(month.strftime('%b %Y'))
                data.append(running_total)
            
            response_data['total_users'] = {'labels': labels, 'data': data}
    
    # ========== BOOKS ADDED ==========
    if not metric or metric == 'books':
        if time_range == '1d':
            # Last 24 hours, hourly
            start_date = now - timedelta(hours=24)
            
            hourly_books = Book.objects.filter(created_at__gte=start_date)\
                .annotate(hour=TruncHour('created_at'))\
                .values('hour')\
                .annotate(count=Count('id'))\
                .order_by('hour')
            
            book_dict = {entry['hour'].strftime('%Y-%m-%d %H:00'): entry['count'] for entry in hourly_books}
            all_hours = [now - timedelta(hours=23-i) for i in range(24)]
            
            labels = [hour.strftime('%H:00') for hour in all_hours]
            data = [book_dict.get(hour.strftime('%Y-%m-%d %H:00'), 0) for hour in all_hours]
            
            response_data['books'] = {'labels': labels, 'data': data}
            
        elif time_range == '7d':
            # Last 7 days, daily
            start_date = (now - timedelta(days=7)).replace(hour=0, minute=0, second=0, microsecond=0)
            
            daily_books = Book.objects.filter(created_at__gte=start_date)\
                .annotate(day=TruncDay('created_at'))\
                .values('day')\
                .annotate(count=Count('id'))\
                .order_by('day')
            
            book_dict = {entry['day'].strftime('%Y-%m-%d'): entry['count'] for entry in daily_books}
            all_days = [(now - timedelta(days=6-i)).replace(hour=0, minute=0, second=0, microsecond=0) for i in range(7)]
            
            labels = [day.strftime('%b %d') for day in all_days]
            data = [book_dict.get(day.strftime('%Y-%m-%d'), 0) for day in all_days]
            
            response_data['books'] = {'labels': labels, 'data': data}
            
        elif time_range == '1m':
            # Last 30 days, daily
            start_date = (now - timedelta(days=30)).replace(hour=0, minute=0, second=0, microsecond=0)
            
            daily_books = Book.objects.filter(created_at__gte=start_date)\
                .annotate(day=TruncDay('created_at'))\
                .values('day')\
                .annotate(count=Count('id'))\
                .order_by('day')
            
            book_dict = {entry['day'].strftime('%Y-%m-%d'): entry['count'] for entry in daily_books}
            all_days = [(now - timedelta(days=29-i)).replace(hour=0, minute=0, second=0, microsecond=0) for i in range(30)]
            
            labels = [day.strftime('%b %d') for day in all_days]
            data = [book_dict.get(day.strftime('%Y-%m-%d'), 0) for day in all_days]
            
            response_data['books'] = {'labels': labels, 'data': data}
            
        elif time_range == '1y':
            # Last 12 months, monthly
            start_date = now - timedelta(days=365)
            
            monthly_books = Book.objects.filter(created_at__gte=start_date)\
                .annotate(month=TruncMonth('created_at'))\
                .values('month')\
                .annotate(count=Count('id'))\
                .order_by('month')
            
            book_dict = {entry['month'].strftime('%Y-%m'): entry['count'] for entry in monthly_books}
            
            all_months = []
            for i in range(12):
                month_date = now - timedelta(days=(11-i)*30)
                month_start = month_date.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
                all_months.append(month_start)
            
            labels = [month.strftime('%b %Y') for month in all_months]
            data = [book_dict.get(month.strftime('%Y-%m'), 0) for month in all_months]
            
            response_data['books'] = {'labels': labels, 'data': data}
            
        else:  # max
            # All time data - use monthly aggregation
            earliest_book = Book.objects.order_by('created_at').first()
            if earliest_book:
                start_date = earliest_book.created_at.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            else:
                start_date = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            
            monthly_books = Book.objects.filter(created_at__gte=start_date)\
                .annotate(month=TruncMonth('created_at'))\
                .values('month')\
                .annotate(count=Count('id'))\
                .order_by('month')
            
            book_dict = {entry['month'].strftime('%Y-%m'): entry['count'] for entry in monthly_books}
            
            all_months = []
            current = start_date
            while current <= now:
                all_months.append(current)
                if current.month == 12:
                    current = current.replace(year=current.year + 1, month=1)
                else:
                    current = current.replace(month=current.month + 1)
            
            labels = [month.strftime('%b %Y') for month in all_months]
            data = [book_dict.get(month.strftime('%Y-%m'), 0) for month in all_months]
            
            response_data['books'] = {'labels': labels, 'data': data}
    
    # ========== SUBSCRIPTIONS (Active Count Over Time) ==========
    if not metric or metric == 'subscriptions':
        points = []
        labels = []
        
        if time_range == '1d':
            # Hourly points for last 24h
            for i in range(24):
                point = now - timedelta(hours=23-i)
                points.append(point)
                labels.append(point.strftime('%H:00'))
                
        elif time_range == '7d':
            # Daily points for last 7 days
            for i in range(7):
                point = (now - timedelta(days=6-i)).replace(hour=23, minute=59, second=59)
                points.append(point)
                labels.append(point.strftime('%b %d'))
                
        elif time_range == '1m':
            # Daily points for last 30 days
            for i in range(30):
                point = (now - timedelta(days=29-i)).replace(hour=23, minute=59, second=59)
                points.append(point)
                labels.append(point.strftime('%b %d'))
                
        elif time_range == '1y':
            # Monthly points for last 12 months
            for i in range(12):
                month_date = now - timedelta(days=(11-i)*30)
                # End of month
                if month_date.month == 12:
                    next_month = month_date.replace(year=month_date.year + 1, month=1, day=1)
                else:
                    next_month = month_date.replace(month=month_date.month + 1, day=1)
                point = next_month - timedelta(seconds=1)
                points.append(point)
                labels.append(point.strftime('%b %Y'))
                
        else:  # max
            # Monthly points from earliest subscription to now
            earliest_sub = Subscription.objects.order_by('start_date').first()
            if earliest_sub:
                start_date = earliest_sub.start_date.replace(day=1)
                current = start_date
                while current <= now.date():
                    # End of month
                    if current.month == 12:
                        next_month = current.replace(year=current.year + 1, month=1, day=1)
                    else:
                        next_month = current.replace(month=current.month + 1, day=1)
                    
                    from datetime import date as date_class
                    point_date = next_month - timedelta(days=1)
                    point = timezone.make_aware(datetime.combine(point_date, datetime.max.time()))
                    points.append(point)
                    labels.append(point.strftime('%b %Y'))
                    
                    current = next_month
            else:
                points = [now]
                labels = [now.strftime('%b %Y')]
        
        # Count active subscriptions at each point
        data_points = []
        for point in points:
            count = Subscription.objects.filter(
                start_date__lte=point.date(),
                end_date__gte=point.date(),
                is_active=True
            ).count()
            data_points.append(count)
        
        response_data['subscriptions'] = {'labels': labels, 'data': data_points}
    
    return JsonResponse(response_data)

@staff_member_required
def live_active_users_data(request):
    """
    Returns live active users count for real-time graph.
    Returns JSON with timestamp and count.
    """
    now = timezone.now()
    active_threshold = now - timedelta(seconds=10)
    active_users_count = User.objects.filter(last_seen__gte=active_threshold).count()
    
    return JsonResponse({
        'timestamp': now.strftime('%H:%M:%S'),
        'active_users_count': active_users_count
    })

# --- User Management ---
from ebook.search_utils import get_weighted_search_results

@staff_member_required
def user_list(request):
    # Only show non-staff users
    users = User.objects.filter(is_staff=False)
    
    # Search
    query = request.GET.get('q')
    if query:
        users = get_weighted_search_results(users, query, {'username': 10, 'email': 5, 'first_name': 3, 'last_name': 3})
    
    # Sort
    sort_by = request.GET.get('sort')
    
    if sort_by == 'username':
        users = users.order_by(Lower('username'))
    elif sort_by == '-username':
        users = users.order_by(Lower('username').desc())
    elif sort_by == 'date_joined':
        users = users.order_by('date_joined')
    elif sort_by == '-date_joined':
        users = users.order_by('-date_joined')
    elif sort_by == 'is_banned':
        users = users.order_by('is_banned')
    elif sort_by == '-is_banned':
        users = users.order_by('-is_banned')
    elif not query:
        # Default sort if NOT searching
        users = users.order_by('-date_joined')
        sort_by = '-date_joined'

    # Pagination
    paginator = Paginator(users, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
        
    return render(request, 'admin_dashboard/user_list.html', {'users': page_obj, 'current_sort': sort_by, 'query': query})

@staff_member_required
def admin_list(request):
    # Only show staff users who are NOT superusers
    admins = User.objects.filter(is_staff=True, is_superuser=False)
    
    # Search
    query = request.GET.get('q')
    if query:
         admins = get_weighted_search_results(admins, query, {'username': 10, 'email': 5, 'first_name': 3, 'last_name': 3})
    
    # Sort
    sort_by = request.GET.get('sort')
    
    if sort_by == 'username':
        admins = admins.order_by(Lower('username'))
    elif sort_by == '-username':
        admins = admins.order_by(Lower('username').desc())
    elif sort_by == 'date_joined':
        admins = admins.order_by('date_joined')
    elif sort_by == '-date_joined':
        admins = admins.order_by('-date_joined')
    elif not query:
        # Default sort
        admins = admins.order_by('-date_joined')
        sort_by = '-date_joined'

    # Pagination
    paginator = Paginator(admins, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
        
    return render(request, 'admin_dashboard/admin_list.html', {'admins': page_obj, 'current_sort': sort_by, 'query': query})

@staff_member_required
def super_admin_list(request):
    super_admins = User.objects.filter(is_superuser=True)
    return render(request, 'admin_dashboard/super_admin_list.html', {'super_admins': super_admins})

@user_passes_test(lambda u: u.is_superuser)
def promote_to_admin(request, user_id):
    if request.method == 'POST':
        print(f"Attempting to promote user {user_id}")
        user = get_object_or_404(User, pk=user_id)
        user.is_staff = True
        user.save()
        print(f"User {user.username} promoted to staff: {user.is_staff}")
    else:
        print("Promote request was not POST")
    return redirect('dashboard_users')

@user_passes_test(lambda u: u.is_superuser)
def demote_admin(request, user_id):
    if request.method == 'POST':
        print(f"Attempting to demote user {user_id}")
        user = get_object_or_404(User, pk=user_id)
        # Prevent self-demotion
        if user != request.user:
            user.is_staff = False
            user.save()
            print(f"User {user.username} demoted from staff: {user.is_staff}")
        else:
            print("Skipping self-demotion")
    else:
        print("Demote request was not POST")
    return redirect('dashboard_admins')

@staff_member_required
def user_ban_form(request, user_id):
    user_to_ban = get_object_or_404(User, pk=user_id)
    
    if request.method == 'POST':
        duration = request.POST.get('duration')
        reason = request.POST.get('ban_reason')

        # Validation: Reason is required (unless unbanning)
        if duration != 'unban' and not reason.strip():
             messages.error(request, 'A reason is required to ban a user.')
             return redirect('dashboard_users')

        # Update Reason
        user_to_ban.ban_reason = reason
        
        # Unban Logic
        if duration == 'unban':
            user_to_ban.is_banned = False
            user_to_ban.banned_until = None
            user_to_ban.is_active = True 
            user_to_ban.save()
            
            # Resolve any pending appeals
            BanAppeal.objects.filter(user=user_to_ban, status='pending').update(status='approved', reviewed_at=timezone.now(), reviewed_by=request.user)
            
            messages.success(request, f'User {user_to_ban.username} has been unbanned.')
            return redirect('dashboard_users')
            
        # Ban Logic
        user_to_ban.is_banned = True
        user_to_ban.last_banned_at = timezone.now()
        
        if duration == 'forever':
            user_to_ban.banned_until = None
        elif duration == '21_days':
            user_to_ban.banned_until = timezone.now() + timedelta(days=21)
        elif duration == '1_day':
            user_to_ban.banned_until = timezone.now() + timedelta(days=1)
        elif duration == '3_days':
            user_to_ban.banned_until = timezone.now() + timedelta(days=3)
        elif duration == '1_week':
            user_to_ban.banned_until = timezone.now() + timedelta(weeks=1)
        elif duration == '1_month':
            user_to_ban.banned_until = timezone.now() + timedelta(days=30)
        else:
            messages.error(request, 'Please select a valid duration.')
            return render(request, 'admin_dashboard/ban_user.html', {'user_to_ban': user_to_ban})
             
        user_to_ban.save()
        messages.success(request, f'User {user_to_ban.username} has been banned.')
        return redirect('dashboard_users')

    return render(request, 'admin_dashboard/ban_user.html', {'user_to_ban': user_to_ban})

# --- Book Management ---
from books.models import Book
@staff_member_required
def book_list(request):
    books = Book.objects.all()
    
    # Search
    query = request.GET.get('q')
    if query:
        books = get_weighted_search_results(books, query, {'title': 10, 'author': 2, 'category': 1})

    # Sort
    sort_by = request.GET.get('sort')
    
    if sort_by == 'title':
        books = books.order_by(Lower('title'))
    elif sort_by == '-title':
        books = books.order_by(Lower('title').desc())
    elif sort_by == 'created_at':
        books = books.order_by('created_at')
    elif sort_by == '-created_at':
        books = books.order_by('-created_at')
    elif sort_by == 'price':
        books = books.order_by('price')
    elif sort_by == '-price':
        books = books.order_by('-price')
    elif not query:
        # Default sort
        books = books.order_by('-created_at')
        sort_by = '-created_at'

    # Pagination
    paginator = Paginator(books, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'admin_dashboard/book_list.html', {'books': page_obj, 'current_sort': sort_by, 'query': query})

@staff_member_required
def book_toggle_active(request, book_id):
    book = get_object_or_404(Book, pk=book_id)
    book.is_active = not book.is_active
    book.save()
    return redirect('dashboard_books')

@staff_member_required
def activate_all_books(request):
    """Activate all books"""
    if request.method == 'POST':
        Book.objects.all().update(is_active=True)
    return redirect('dashboard_books')

@staff_member_required
def delist_all_books(request):
    """Delist (deactivate) all books"""
    if request.method == 'POST':
        Book.objects.all().update(is_active=False)
    return redirect('dashboard_books')

@staff_member_required
def toggle_all_books(request):
    """Toggle active status of all books"""
    if request.method == 'POST':
        from django.db.models import Case, When, Value, BooleanField
        Book.objects.all().update(
            is_active=Case(
                When(is_active=True, then=Value(False)),
                When(is_active=False, then=Value(True)),
                output_field=BooleanField(),
            )
        )
    return redirect('dashboard_books')

@staff_member_required
def book_create(request):
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect('dashboard_books')
    else:
        form = BookForm()
    return render(request, 'admin_dashboard/book_form.html', {'form': form, 'title': 'Add New Book'})

@staff_member_required
def book_edit(request, book_id):
    book = get_object_or_404(Book, pk=book_id)
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES, instance=book)
        if form.is_valid():
            form.save()
            return redirect('dashboard_books')
    else:
        form = BookForm(instance=book)
    return render(request, 'admin_dashboard/book_form.html', {'form': form, 'title': f'Edit {book.title}'})

# --- Subscription Management ---
from subscriptions.models import SubscriptionPlan
@staff_member_required
def subscription_list(request):
    plans = SubscriptionPlan.objects.all()
    return render(request, 'admin_dashboard/subscription_list.html', {'plans': plans})



# --- Comment Management ---
from transactions.models import Comment
@staff_member_required
def delete_comment(request, comment_id):
    comment = get_object_or_404(Comment, pk=comment_id)
    book_id = comment.book.id
    comment.delete()
    return redirect('book_detail', book_id=book_id)

# Subscription Edit View
@staff_member_required
def subscription_edit(request, plan_id):
    plan = get_object_or_404(SubscriptionPlan, id=plan_id)
    
    if request.method == 'POST':
        form = SubscriptionPlanForm(request.POST, instance=plan)
        if form.is_valid():
            form.save()
            messages.success(request, f'{plan.name} plan updated successfully!')
            return redirect('dashboard_subscriptions')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = SubscriptionPlanForm(instance=plan)
    
    # Discount options (0, 5, 10, 15, ..., 95)
    discount_options = list(range(0, 100, 5))
    
    # We still pass 'plan' for template compatibility if needed, but mostly 'form'
    return render(request, 'admin_dashboard/subscription_edit.html', {
        'form': form,
        'plan': plan, # Kept for template access to ID/Name if not using form.instance
        'discount_options': discount_options
    })

# Subscription Create View
@staff_member_required
def subscription_create(request):
    if request.method == 'POST':
        form = SubscriptionPlanForm(request.POST)
        if form.is_valid():
            plan = form.save()
            messages.success(request, f'{plan.name} plan created successfully!')
            return redirect('dashboard_subscriptions')
        else:
             messages.error(request, 'Please correct the errors below.')
    else:
        form = SubscriptionPlanForm()
    
    # Discount options (0, 5, 10, 15, ..., 95)
    discount_options = list(range(0, 100, 5))
    
    return render(request, 'admin_dashboard/subscription_create.html', {
        'form': form,
        'discount_options': discount_options
    })

# Subscription Toggle Active
@staff_member_required
def subscription_toggle_active(request, plan_id):
    if not request.user.is_superuser:
        messages.error(request, 'Only super admins can modify subscription status.')
        return redirect('dashboard_subscriptions')

    plan = get_object_or_404(SubscriptionPlan, id=plan_id)
    plan.is_active = not plan.is_active
    plan.save()
    
    status = "activated" if plan.is_active else "deactivated"
    messages.success(request, f'Subscription plan "{plan.name}" has been {status}.')
    return redirect('dashboard_subscriptions')

# Subscription Delete
@staff_member_required
def subscription_delete(request, plan_id):
    if not request.user.is_superuser:
        messages.error(request, 'Only super admins can delete subscription plans.')
        return redirect('dashboard_subscriptions')

    plan = get_object_or_404(SubscriptionPlan, id=plan_id)
    
    # Check for active subscriptions linked to this plan
    from subscriptions.models import Subscription
    active_subs_count = Subscription.objects.filter(plan=plan, is_active=True).count()
    
    if active_subs_count > 0:
        messages.error(request, f'Cannot delete plan "{plan.name}" because it has {active_subs_count} active subscriber(s). Please deactivate it instead.')
        return redirect('dashboard_subscriptions')
    
    plan.delete()
    messages.success(request, f'Subscription plan "{plan.name}" has been deleted successfully.')
    return redirect('dashboard_subscriptions')

# Active Subscribers List
@staff_member_required
def active_subscribers(request):
    # Import Subscription here to avoid circular imports if any, keeping it close to usage
    from subscriptions.models import Subscription
    
    subscriptions = Subscription.objects.filter(is_active=True).select_related('user', 'plan').order_by('-start_date')
    
    # Count per plan
    plan_counts = Subscription.objects.filter(is_active=True).values('plan__name').annotate(count=Count('id')).order_by('plan__name')
    
    return render(request, 'admin_dashboard/active_subscribers.html', {
        'subscriptions': subscriptions,
        'plan_counts': plan_counts
    })
