from django.utils import timezone
from django.contrib.auth import logout
from django.shortcuts import render

class BanCheckMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and request.user.is_banned:
            # Whitelist: Allow access to admin, static files, logout, AND appeal
            if request.path.startswith('/admin/') or request.path.startswith('/static/') or request.path.endswith('/logout/') or request.path.endswith('/submit-appeal/'):
                pass
            else:
                # Check for appeal status
                from admin_dashboard.models import BanAppeal
                from datetime import timedelta
                
                latest_appeal = BanAppeal.objects.filter(user=request.user).order_by('-created_at').first()
                appeal_pending = False
                appeal_rejected = False
                next_appeal_time = None
                
                # If user has been re-banned, ignore appeals from BEFORE the current ban
                if latest_appeal and request.user.last_banned_at:
                    if latest_appeal.created_at < request.user.last_banned_at:
                        latest_appeal = None
                
                if latest_appeal:
                    now = timezone.now()
                    
                    # Case 1: Pending Appeal
                    if latest_appeal.status == 'pending':
                        # If pending for less than 2 days, show pending status
                        if latest_appeal.created_at > now - timedelta(days=2):
                            appeal_pending = True
                        # If pending > 2 days, we allow re-submission
                    
                    # Case 2: Rejected Appeal
                    elif latest_appeal.status == 'rejected':
                        # If rejected less than 7 days ago, show rejected status + cooldown
                        if latest_appeal.reviewed_at and latest_appeal.reviewed_at > now - timedelta(days=7):
                            appeal_rejected = True
                            next_appeal_time = latest_appeal.reviewed_at + timedelta(days=7)

                context = {
                    'appeal_pending': appeal_pending,
                    'appeal_rejected': appeal_rejected,
                    'next_appeal_time': next_appeal_time
                }

                # Permanent Ban
                if not request.user.banned_until:
                    return render(request, 'users/banned.html', context, status=403)
                
                # Temporary Ban (Active)
                if request.user.banned_until > timezone.now():
                    context['banned_until'] = request.user.banned_until
                    return render(request, 'users/banned.html', context, status=403)
                
                # Temporary Ban (Expired) - Unban user
                user = request.user
                user.is_banned = False
                user.banned_until = None
                user.save()

        response = self.get_response(request)
        return response

class ActiveUserMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            now = timezone.now()
            if not request.user.last_seen or (now - request.user.last_seen).total_seconds() > 10:
                request.user.last_seen = now
                request.user.save(update_fields=['last_seen'])
        
        response = self.get_response(request)
        return response

class AccessRestrictionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Restriction 1: Django Admin (/admin/) - Superuser Only
        if request.path.startswith('/admin/'):
            if not request.user.is_authenticated or not request.user.is_superuser:
                return render(request, '404.html', status=404)

        # Restriction 2: Admin Dashboard - Staff Only
        # We assume the dashboard URL starts with /dashboard/ or similar. 
        # Checking logic: If path starts with /dashboard/, require is_staff.
        if request.path.startswith('/dashboard/'):
            if not request.user.is_authenticated or not request.user.is_staff:
                return render(request, '404.html', status=404)

        response = self.get_response(request)
        return response
