
import os
import django
import sys
from django.db.models import Count

sys.path.append(os.getcwd())
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ebook.settings')
django.setup()

from books.models import Book

print("--- Category Audit ---")
# Get all distinct categories
categories = Book.objects.values('category').annotate(count=Count('id')).order_by('category')

print(f"{'Category':<30} | {'Count':<5} | {'Notes'}")
print("-" * 50)

for cat in categories:
    name = cat['category']
    count = cat['count']
    notes = []
    
    if name != name.strip():
        notes.append("Trailing/Leading whitespace")
    
    # Check for case-insensitive duplicates
    others = Book.objects.filter(category__iexact=name).values_list('category', flat=True).distinct()
    if len(others) > 1:
        notes.append(f"Case variants: {list(others)}")

    print(f"'{name}':<30 | {count:<5} | {', '.join(notes)}")

print("\n--- books/views.py Logic Check ---")
# Check how many books would be excluded by the 'SEASONAL' filter in categories
seasonal_in_cats = Book.objects.filter(book_type='SEASONAL').values('category').annotate(count=Count('id'))
if seasonal_in_cats:
    print("WARNING: Some books are hidden from Category lists because they are SEASONAL:")
    for sc in seasonal_in_cats:
        print(f"  Category '{sc['category']}': {sc['count']} seasonal books hidden")
else:
    print("No seasonal books hidden from categories.")
