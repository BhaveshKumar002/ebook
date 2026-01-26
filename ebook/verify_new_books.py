
import os
import django
import sys

sys.path.append(os.getcwd())
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ebook.settings')
django.setup()

from books.models import Book

print("--- Verifying New Books in Database ---")
new_titles = ['Cosmos', 'Watchmen', 'The Republic', 'Born to Run', 'Cold Case Files']
found_books = Book.objects.filter(title__in=new_titles)

if found_books:
    print(f"Found {found_books.count()} out of {len(new_titles)} sampled new books:")
    print(f"{'ID':<5} | {'Title':<20} | {'Category':<15}")
    print("-" * 50)
    for b in found_books:
        print(f"{b.id:<5} | {b.title:<20} | {b.category:<15}")
else:
    print("No new books found! Something went wrong.")

print("\nTotal Books in Database:", Book.objects.count())
