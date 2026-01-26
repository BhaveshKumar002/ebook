import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ebook.settings')
django.setup()

from subscriptions.models import SubscriptionPlan
from django.utils import timezone
from books.models import Book

with open("verify_output.txt", "w") as f:
    f.write(f"--- Server Time: {timezone.now()} ---\n")
    f.write(f"--- Server Date: {timezone.now().date()} ---\n")

    f.write("\n--- Checking Subscription ---\n")
    try:
        plan = SubscriptionPlan.objects.get(name='PRO_PLUS')
        # FORCE UPDATE FOR VERIFICATION
        plan.monthly_discount = 50
        plan.monthly_discount_mode = 'SCHEDULED'
        plan.monthly_discount_start_date = timezone.now().date()
        plan.monthly_discount_end_date = timezone.now().date() + timezone.timedelta(days=2)
        plan.save()
        
        f.write(f"Plan: {plan.name}\n")
        f.write(f"Monthly Discount: {plan.monthly_discount}% (Mode: {plan.monthly_discount_mode})\n")
        f.write(f"Dates: {plan.monthly_discount_start_date} to {plan.monthly_discount_end_date}\n")
        
        is_active = plan.is_monthly_discount_active
        f.write(f"Is Active? {is_active}\n")
        f.write(f"Base Price: {plan.base_monthly_price}\n")
        f.write(f"Final Price: {plan.final_monthly_price}\n")
    except SubscriptionPlan.DoesNotExist:
        f.write("PRO_PLUS plan not found\n")

    f.write("\n--- Checking Book ---\n")
    try:
        book = Book.objects.get(title__icontains="The Funnies")
        f.write(f"Book: {book.title}\n")
        f.write(f"Discount: {book.discount_percentage}% (Mode: {book.discount_mode})\n")
        f.write(f"Dates: {book.discount_start_date} to {book.discount_end_date}\n")
        
        is_active = book.is_discount_active
        f.write(f"Is Active? {is_active}\n")
        f.write(f"Base Total: {book.price}\n")
        f.write(f"Final Total: {book.final_price}\n")
    except Book.DoesNotExist:
        f.write("Book 'The Funnies' not found\n")
