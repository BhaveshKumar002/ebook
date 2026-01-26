from django.core.management.base import BaseCommand
from books.models import Book
import random

class Command(BaseCommand):
    help = 'Populates the database with some story books'

    def handle(self, *args, **kwargs):
        books_data = [
            {
                'title': 'The Lost Kingdom',
                'author': 'Sarah Jenkins',
                'description': 'A fantasy adventure about a hidden realm.',
                'category': 'Fantasy',
                'price': 15.99,
                'book_type': 'PAID'
            },
            {
                'title': 'Bedtime Stories for Kids',
                'author': 'Emily White',
                'description': 'A collection of soothing tales for children.',
                'category': 'Children',
                'price': 0.00,
                'book_type': 'FREE'
            },
            {
                'title': 'Mystery at the Manor',
                'author': 'Arthur Conan',
                'description': 'A classic whodunit set in Victorian England.',
                'category': 'Mystery',
                'price': 12.50,
                'book_type': 'PAID'
            },
            {
                'title': 'Space Odyssey 3000',
                'author': 'Isaac Clarke',
                'description': 'Sci-fi thriller about deep space exploration.',
                'category': 'Sci-Fi',
                'price': 20.00,
                'book_type': 'SUBSCRIPTION'
            },
            {
                'title': 'The Little Hero',
                'author': 'Mark Twain Jr.',
                'description': 'An inspiring story of a small boy with big dreams.',
                'category': 'Children',
                'price': 5.99,
                'book_type': 'PAID'
            },
            {
                'title': 'Dragon Tamer',
                'author': 'Julia Scale',
                'description': 'Learn how to train your dragon in 30 days.',
                'category': 'Fantasy',
                'price': 0.00,
                'book_type': 'FREE'
            },
            {
                'title': 'Haunted Woods',
                'author': 'R.L. Spook',
                'description': 'Scary stories to tell in the dark.',
                'category': 'Horror',
                'price': 9.99,
                'book_type': 'PAID'
            },
            {
                'title': 'The Golden Compass',
                'author': 'Philip P.',
                'description': 'A journey to the frozen north.',
                'category': 'Adventure',
                'price': 14.50,
                'book_type': 'SUBSCRIPTION'
            },
            {
                'title': 'Fairy Tales Vol 1',
                'author': 'Grimm Brothers',
                'description': 'Classic original fairy tales.',
                'category': 'Classic',
                'price': 0.00,
                'book_type': 'FREE'
            },
            {
                'title': 'Ocean Deep',
                'author': 'Marina Blue',
                'description': 'Discovering the secrets of the Mariana Trench.',
                'category': 'Adventure',
                'price': 18.00,
                'book_type': 'PAID'
            },
            {
                'title': 'Cyberpunk City',
                'author': 'Neon Lights',
                'description': 'A high-tech low-life story.',
                'category': 'Sci-Fi',
                'price': 22.99,
                'book_type': 'SUBSCRIPTION'
            },
             {
                'title': 'Winter Wonderland',
                'author': 'Holly Frost',
                'description': 'A magical story for the holiday season.',
                'category': 'Children',
                'price': 8.99,
                'book_type': 'SEASONAL'
             }
        ]

        for book in books_data:
            b, created = Book.objects.get_or_create(
                title=book['title'],
                defaults={
                    'author': book['author'],
                    'description': book['description'],
                    'category': book['category'],
                    'price': book['price'],
                    'book_type': book['book_type']
                }
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'Successfully created book "{book["title"]}"'))
            else:
                 self.stdout.write(self.style.WARNING(f'Book "{book["title"]}" already exists'))

