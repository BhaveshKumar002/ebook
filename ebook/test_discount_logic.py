from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
from books.models import Book

# Mocking the propery logic locally to test the concept without saving to DB if possible, 
# OR just creating an unsaved instance.

print("--- Testing Discount Logic ---")

# Base Price: $100
# Discount: 20% -> Target Price: $80

# Scenario 1: Discount Period is OVER (Ended yesterday)
print("\n1. Scenario: Discount Expired (Ended yesterday)")
book_expired = Book(
    title="Expired Book",
    price=Decimal("100.00"),
    discount_percentage=20,
    discount_mode='SCHEDULED',
    discount_start_date=timezone.now() - timedelta(days=5),
    discount_end_date=timezone.now() - timedelta(days=1)
)
print(f"   Current Time: {timezone.now()}")
print(f"   End Date:     {book_expired.discount_end_date}")
print(f"   Final Price:  ${book_expired.final_price}")
if book_expired.final_price == 100:
    print("   ✅ SUCCESS: Price reset to base price.")
else:
    print("   ❌ FAILURE: Discount still applied.")

# Scenario 2: Discount Period is ACTIVE (Ends tomorrow)
print("\n2. Scenario: Discount Active (Ends tomorrow)")
book_active = Book(
    title="Active Book",
    price=Decimal("100.00"),
    discount_percentage=20,
    discount_mode='SCHEDULED',
    discount_start_date=timezone.now() - timedelta(days=1),
    discount_end_date=timezone.now() + timedelta(days=1)
)
print(f"   Current Time: {timezone.now()}")
print(f"   End Date:     {book_active.discount_end_date}")
print(f"   Final Price:  ${book_active.final_price}")
if book_active.final_price == 80:
    print("   ✅ SUCCESS: Discount applied.")
else:
    print("   ❌ FAILURE: Discount NOT applied.")

# Scenario 3: Discount Period is FUTURE (Starts tomorrow)
print("\n3. Scenario: Discount Future (Starts tomorrow)")
book_future = Book(
    title="Future Book",
    price=Decimal("100.00"),
    discount_percentage=20,
    discount_mode='SCHEDULED',
    discount_start_date=timezone.now() + timedelta(days=1),
    discount_end_date=timezone.now() + timedelta(days=5)
)
print(f"   Current Time: {timezone.now()}")
print(f"   Start Date:   {book_future.discount_start_date}")
print(f"   Final Price:  ${book_future.final_price}")
if book_future.final_price == 100:
    print("   ✅ SUCCESS: Price remains base price (not started).")
else:
    print("   ❌ FAILURE: Discount applied too early.")
