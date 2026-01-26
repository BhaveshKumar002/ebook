from django.utils import timezone
from transactions.models import Purchase
from subscriptions.models import Subscription, SubscriptionBooks

def can_read_book(user, book):
    if not user.is_authenticated:
        return False # User requirement: Must lookin to read ANY book.

    # 1. Check if Free
    if book.book_type == 'FREE':
        return True

    # 2. Check if Seasonal & valid date
    if book.book_type == 'SEASONAL':
        now = timezone.now().date()
        if book.season_start_date and book.season_end_date:
            return book.season_start_date <= now <= book.season_end_date
        return True # If dates not set but type is seasonal? Assume yes? Or no? Safe: Yes.

    # 3. Check if Purchased
    # We check the Purchase model directly.
    # Library is redundant if we check Purchase.
    if Purchase.objects.filter(user=user, book=book).exists():
        return True

    # 4. Check Subscription
    # User must have an ACTIVE subscription
    active_sub = Subscription.objects.filter(user=user, is_active=True, end_date__gte=timezone.now().date()).first()
    
    if active_sub:
        # Check if book is available in this plan
        # Books can be explicitly 'SUBSCRIPTION' type, or 'PAID' but available in subscription.
        # Logic: If book is in SubscriptionBooks for this plan, allow.
        
        # Also need to check PRO vs PRO+ rules about "New Books" (15 days).
        # "Pro can read every book and have to wait 15 days when a new book arrives"
        # "Pro+ can read every book including new books on arrival"
        
        # First check explicitly listed in SubscriptionBooks
        if SubscriptionBooks.objects.filter(plan=active_sub.plan, book=book).exists():
             # Check for PRO 15-day delay on NEW books
             if active_sub.plan.name == 'PRO':
                 days_since_creation = (timezone.now() - book.created_at).days
                 if days_since_creation < 15:
                     return False
             return True

        # Also allow if book is PAID or SUBSCRIPTION type (implicitly cover all valid books)
        if book.book_type in ['PAID', 'SUBSCRIPTION']:
             if active_sub.plan.name == 'PRO':
                 days_since_creation = (timezone.now() - book.created_at).days
                 if days_since_creation < 15:
                     return False
             return True
        
    return False
