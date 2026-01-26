import os
import django
import sys
sys.path.append(os.getcwd())

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ebook.settings')
django.setup()

from books.models import Book

try:
    book = Book.objects.get(title__icontains="Secrets of the Ocean")
    print(f"Title: {book.title}")
    print(f"Type: {book.book_type}")
    print(f"Price: {book.price}")
    print(f"ID: {book.id}")
except Book.DoesNotExist:
    print("Book 'Secrets of the Ocean' not found.")
