from django.utils import timezone
from datetime import timedelta, datetime
from .models import BanAppeal, AdminNotification

def pending_appeals_count(request):
    if request.user.is_authenticated and request.user.is_staff:
        # ---------------------------------------------------------
        # Lazy Check for Automated Reminders (Run on every admin request)
        # ---------------------------------------------------------
        pending_count = BanAppeal.objects.filter(status='pending').count()
        if pending_count > 0:
            # Check last reminder
            last_reminder = AdminNotification.objects.filter(notification_type='reminder').order_by('-created_at').first()
            should_create = False
            
            if not last_reminder:
                should_create = True
            else:
                time_since = timezone.now() - last_reminder.created_at
                # User requested 4 hours interval
                if time_since > timedelta(hours=4):
                    should_create = True
                    
            if should_create:
                AdminNotification.objects.create(
                    title="Action Required: Pending Appeals",
                    message=f"{pending_count} ban appeals are awaiting your review. Please prioritize clearing the queue.",
                    notification_type='reminder'
                )
        else:
            # If queue is empty, check if we need to send a "Queue Cleared" message.
            # We send this IF there has been activity (reviews) since the last "Queue Cleared" message.
            last_cleared = AdminNotification.objects.filter(title="Queue Cleared").order_by('-created_at').first()
            
            should_notify_cleared = False
            
            if not last_cleared:
                # If never sent before, and we have reviewed appeals, send it.
                if BanAppeal.objects.filter(status__in=['approved', 'rejected']).exists():
                    should_notify_cleared = True
            else:
                # Check for any appeals reviewed AFTER the last "Queue Cleared" message
                reviewed_since = BanAppeal.objects.filter(
                    status__in=['approved', 'rejected'],
                    reviewed_at__gt=last_cleared.created_at
                ).exists()
                
                if reviewed_since:
                    should_notify_cleared = True
            
            if should_notify_cleared:
                AdminNotification.objects.create(
                    title="Queue Cleared",
                    message="All pending ban appeals have been successfully reviewed. No further action is required at this time.",
                    notification_type='info'
                )
        # ---------------------------------------------------------

        # Check session for last read time
        last_read_str = request.session.get('last_notification_read')
        
        if last_read_str:
            try:
                last_read = datetime.fromisoformat(last_read_str)
            except (ValueError, TypeError):
                last_read = timezone.now() - timedelta(hours=24)
        else:
            # Default to 24h ago if never visited
            last_read = timezone.now() - timedelta(hours=24)
            
        # Count messages newer than last read
        notifications_count = AdminNotification.objects.filter(created_at__gt=last_read).count()
        
        return {
            'pending_appeals_count': pending_count,
            'recent_notifications_count': notifications_count
        }
    return {
        'pending_appeals_count': 0,
        'recent_notifications_count': 0
    }
