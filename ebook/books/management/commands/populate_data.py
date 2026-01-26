from django.core.management.base import BaseCommand
from books.models import Book
from subscriptions.models import SubscriptionPlan, SubscriptionPlanPrice

class Command(BaseCommand):
    help = 'Populates the database with dummy data'

    def handle(self, *args, **kwargs):
        # Create Plans
        plan_pro, _ = SubscriptionPlan.objects.get_or_create(
            name='PRO', defaults={'description': 'Access to most books. 15 day wait for new releases.'}
        )
        plan_plus, _ = SubscriptionPlan.objects.get_or_create(
            name='PRO_PLUS', defaults={'description': 'Access to ALL books including new releases.'}
        )
        
        # Create Prices
        SubscriptionPlanPrice.objects.get_or_create(plan=plan_pro, billing_cycle='MONTHLY', defaults={'price': 9.99})
        SubscriptionPlanPrice.objects.get_or_create(plan=plan_pro, billing_cycle='ANNUAL', defaults={'price': 99.99})
        SubscriptionPlanPrice.objects.get_or_create(plan=plan_plus, billing_cycle='MONTHLY', defaults={'price': 14.99})
        SubscriptionPlanPrice.objects.get_or_create(plan=plan_plus, billing_cycle='ANNUAL', defaults={'price': 149.99})

        # Create Books
        books_data = [
            {'title': 'The Python Journey', 'author': 'Guido', 'type': 'FREE', 'price': 0.00, 'category': 'Tech'},
            {'title': 'Django Unchained', 'author': 'Django Rest', 'type': 'FREE', 'price': 0.00, 'category': 'Tech'},
            {'title': 'Secrets of the Ocean', 'author': 'Captain Nemo', 'type': 'PAID', 'price': 19.99, 'category': 'Fiction'},
            {'title': 'Mountain Climbing', 'author': 'Edmund H.', 'type': 'PAID', 'price': 24.99, 'category': 'Adventure'},
            {'title': 'Summer Vibes', 'author': 'Sun Shine', 'type': 'SEASONAL', 'price': 0.00, 'category': 'Lifestyle'},
            {'title': 'Winter Coding', 'author': 'Snow Man', 'type': 'SEASONAL', 'price': 0.00, 'category': 'Tech'},
            {'title': 'Advanced Algorithms', 'author': 'Knuth', 'type': 'SUBSCRIPTION', 'price': 50.00, 'category': 'Education'},
            {'title': 'Design Patterns', 'author': 'Gang of Four', 'type': 'SUBSCRIPTION', 'price': 45.00, 'category': 'Tech'},
            
            # New Categories
            # Romance
            {'title': 'Love in Paris', 'author': 'Amour A.', 'type': 'PAID', 'price': 12.99, 'category': 'Romance'},
            {'title': 'Sunset Heart', 'author': 'Rose P.', 'type': 'FREE', 'price': 0.00, 'category': 'Romance'},
            # Fantasy
            {'title': 'Dragon Keep', 'author': 'Merlin W.', 'type': 'PAID', 'price': 15.99, 'category': 'Fantasy'},
            {'title': 'The Magic Wand', 'author': 'Fairy G.', 'type': 'SUBSCRIPTION', 'price': 20.00, 'category': 'Fantasy'},
            # Thriller
            {'title': 'Night Stalker', 'author': 'Shadow X.', 'type': 'PAID', 'price': 18.99, 'category': 'Thriller'},
            {'title': 'The Missing Key', 'author': 'Detective J.', 'type': 'SUBSCRIPTION', 'price': 22.00, 'category': 'Thriller'},
            # Biography
            {'title': 'Steve Jobs: The Man', 'author': 'Isaacson', 'type': 'PAID', 'price': 25.00, 'category': 'Biography'},
            {'title': 'Becoming Leader', 'author': 'John DOE', 'type': 'FREE', 'price': 0.00, 'category': 'Biography'},
            # History
            {'title': 'Ancient Rome', 'author': 'Caesar J.', 'type': 'SUBSCRIPTION', 'price': 30.00, 'category': 'History'},
            {'title': 'World War II', 'author': 'Winston C.', 'type': 'PAID', 'price': 29.99, 'category': 'History'},
            # Self-Help
            {'title': 'Atomic Habits II', 'author': 'Clear J.', 'type': 'PAID', 'price': 14.99, 'category': 'Self-Help'},
            {'title': 'Mindfulness Daily', 'author': 'Guru O.', 'type': 'FREE', 'price': 0.00, 'category': 'Self-Help'},
            # Cooking
            {'title': 'Master Chef', 'author': 'Gordon R.', 'type': 'PAID', 'price': 35.00, 'category': 'Cooking'},
            {'title': 'Vegan Delight', 'author': 'Green L.', 'type': 'FREE', 'price': 0.00, 'category': 'Cooking'},
            # Business
            {'title': 'Zero to One', 'author': 'Peter T.', 'type': 'PAID', 'price': 19.99, 'category': 'Business'},
            {'title': 'Marketing 101', 'author': 'Kotler P.', 'type': 'SUBSCRIPTION', 'price': 40.00, 'category': 'Business'},
            # Comics
            {'title': 'Spider Hero', 'author': 'Stan L.', 'type': 'FREE', 'price': 0.00, 'category': 'Comics'},
            {'title': 'Bat Vigilante', 'author': 'Bob K.', 'type': 'PAID', 'price': 9.99, 'category': 'Comics'},
            {'title': 'The Funnies', 'author': 'Artist A.', 'type': 'FREE', 'price': 0.00, 'category': 'Comics'},
            # Travel
            {'title': 'Lonely Planet: Japan', 'author': 'Traveler T.', 'type': 'SUBSCRIPTION', 'price': 25.00, 'category': 'Travel'},
            {'title': 'Backpacking Europe', 'author': 'Rick S.', 'type': 'FREE', 'price': 0.00, 'category': 'Travel'},
            # Poetry
            {'title': 'Leaves of Grass', 'author': 'Whitman W.', 'type': 'FREE', 'price': 0.00, 'category': 'Poetry'},
            {'title': 'Modern Verse', 'author': 'Poet X.', 'type': 'PAID', 'price': 11.99, 'category': 'Poetry'},
            
            # Massive Expansion
            # Science
            {'title': 'Cosmos', 'author': 'Carl S.', 'type': 'PAID', 'price': 15.00, 'category': 'Science'},
            {'title': 'Physics for All', 'author': 'Einstein A.', 'type': 'FREE', 'price': 0.00, 'category': 'Science'},
            # Philosophy
            {'title': 'Beyond Good and Evil', 'author': 'Nietzsche', 'type': 'FREE', 'price': 0.00, 'category': 'Philosophy'},
            {'title': 'The Republic', 'author': 'Plato', 'type': 'FREE', 'price': 0.00, 'category': 'Philosophy'},
            # Art
            {'title': 'The Story of Art', 'author': 'Gombrich', 'type': 'PAID', 'price': 40.00, 'category': 'Art'},
            {'title': 'Painting 101', 'author': 'Ross B.', 'type': 'FREE', 'price': 0.00, 'category': 'Art'},
            # Music
            {'title': 'Music Theory', 'author': 'Bach', 'type': 'SUBSCRIPTION', 'price': 20.00, 'category': 'Music'},
            {'title': 'History of Jazz', 'author': 'Miles D.', 'type': 'PAID', 'price': 18.00, 'category': 'Music'},
            # Sports
            {'title': 'Born to Run', 'author': 'McDougall', 'type': 'PAID', 'price': 12.00, 'category': 'Sports'},
            {'title': 'Soccer Tactics', 'author': 'Pep G.', 'type': 'SUBSCRIPTION', 'price': 25.00, 'category': 'Sports'},
            # True Crime
            {'title': 'Cold Case Files', 'author': 'Investigator X', 'type': 'PAID', 'price': 9.99, 'category': 'True Crime'},
            {'title': 'The heist', 'author': 'Unknown', 'type': 'FREE', 'price': 0.00, 'category': 'True Crime'},
            # Religion & Spirituality
            {'title': 'The Tao', 'author': 'Lao Tzu', 'type': 'FREE', 'price': 0.00, 'category': 'Religion'},
            {'title': 'Modern Zen', 'author': 'Watts A.', 'type': 'PAID', 'price': 10.00, 'category': 'Religion'},
            # Health & Fitness
            {'title': 'Yoga Anatomy', 'author': 'Kaminoff', 'type': 'PAID', 'price': 22.00, 'category': 'Health'},
            {'title': 'Keto Diet', 'author': 'Dr. Berg', 'type': 'FREE', 'price': 0.00, 'category': 'Health'},
            # Psychology
            {'title': 'Thinking, Fast and Slow', 'author': 'Kahneman', 'type': 'PAID', 'price': 16.00, 'category': 'Psychology'},
            {'title': 'Dream Analysis', 'author': 'Freud', 'type': 'FREE', 'price': 0.00, 'category': 'Psychology'},
            # Politics
            {'title': 'The Prince', 'author': 'Machiavelli', 'type': 'FREE', 'price': 0.00, 'category': 'Politics'},
            {'title': 'Democracy Now', 'author': 'Analyst Y', 'type': 'SUBSCRIPTION', 'price': 15.00, 'category': 'Politics'},
            # Reference
            {'title': 'Encyclopedia of Everything', 'author': 'Editors', 'type': 'SUBSCRIPTION', 'price': 100.00, 'category': 'Reference'},
            {'title': 'Dictionary of Slang', 'author': 'Urban', 'type': 'FREE', 'price': 0.00, 'category': 'Reference'},
            # Graphic Novels
            {'title': 'Watchmen', 'author': 'Moore', 'type': 'PAID', 'price': 20.00, 'category': 'Graphic Novels'},
            {'title': 'Maus', 'author': 'Spiegelman', 'type': 'PAID', 'price': 18.00, 'category': 'Graphic Novels'},
        ]

        for b in books_data:
            Book.objects.get_or_create(
                title=b['title'],
                defaults={
                    'author': b['author'],
                    'book_type': b['type'],
                    'price': b['price'],
                    'category': b['category'],
                    'description': f"A great book about {b['title']}"
                }
            )

        self.stdout.write(self.style.SUCCESS('Successfully populated dummy data'))
