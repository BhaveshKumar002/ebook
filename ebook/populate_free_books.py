
import os
import django
import random

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ebook.settings')
django.setup()

from books.models import Book

titles = [
    "The Silent Forest", "Echoes of Time", "Whispering Shadows", "The Lost City", "Starlight Journey",
    "Beyond the Horizon", "The Crystal Key", "Secrets of the Deep", "The forgotten Realm", "Winter's Tale",
    "Summer Breeze", "Autumn Leaves", "Spring Awakening", "The Golden Compass", "Silver Linings",
    "Crimson Skies", "Azure Dreams", "Emerald City", "Obsidian Tower", "Diamond Dust"
]

authors = [
    "John Doe", "Jane Smith", "Alice Johnson", "Bob Wilson", "Charlie Brown",
    "Diana Prince", "Clark Kent", "Bruce Wayne", "Peter Parker", "Tony Stark"
]

for i in range(20):
    title = f"{random.choice(titles)} {i+1}"
    author = random.choice(authors)
    description = f"This is a sample description for {title}."
    
    Book.objects.create(
        title=title,
        author=author,
        description=description,
        price=0.00,
        book_type='FREE',
        is_active=True
    )

print("Successfully added 20 free books!")
