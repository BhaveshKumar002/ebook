from django.db import models
from django.conf import settings
from books.models import Book
from subscriptions.models import SubscriptionPlan

class Wishlist(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    added_at = models.DateTimeField(auto_now_add=True)

class Comment(models.Model):
    # ERD: Table comments
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    comment_text = models.TextField()
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'comments'

class Payment(models.Model):
    class PaymentType(models.TextChoices):
        BOOK = 'BOOK', 'Book'
        SUBSCRIPTION = 'SUBSCRIPTION', 'Subscription'
    
    class Status(models.TextChoices):
        SUCCESS = 'SUCCESS', 'Success'
        FAILED = 'FAILED', 'Failed'
        REFUNDED = 'REFUNDED', 'Refunded'

    class PlanType(models.TextChoices):
        # ERD Table payments Plan Enum(PRO, PRO_PLUS). 
        # But payment can be for BOOK too. 
        # I'll make it nullable or include 'NONE' or just use the choices from SubscriptionPlan.
        PRO = 'PRO', 'Pro'
        PRO_PLUS = 'PRO_PLUS', 'Pro Plus'
        NONE = 'NONE', 'None' 

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_type = models.CharField(max_length=20, choices=PaymentType.choices)
    status = models.CharField(max_length=20, choices=Status.choices)
    plan = models.CharField(max_length=20, choices=PlanType.choices, blank=True, null=True)
    transaction_id = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

class Purchase(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    price_paid = models.DecimalField(max_digits=10, decimal_places=2)
    purchase_date = models.DateTimeField(auto_now_add=True)

class Library(models.Model):
    # ERD: Library { id, purchased_books }
    # As discussed, I will link it to Purchase logic, but for Table completeness:
    # If this is JUST a list of purchased books, it lacks a user? 
    # "Ref: 'purchases'.'id' < 'Library'.'purchased_books'"
    # This implies Library.purchased_books is a ForeignKey to Purchase (or 1-1).
    # "in the Library table... This will consists of user purchased books"
    # I will assume Library is a join model between User and Book, but the ERD is weird.
    # I'll implement it as:
    # id (pk)
    # purchased_books (FK to Purchase)
    purchased_books = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name='library_entry')

    class Meta:
        verbose_name_plural = "Library"

class ReadingHistory(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    last_read_page = models.IntegerField(default=0)
    time_spent_seconds = models.IntegerField(default=0) # New field for trending logic
    updated_at = models.DateTimeField(auto_now=True)
    # ERD says Last_read_page int.
    
    
    def get_formatted_date(self):
        return self.updated_at.strftime("%b %d, %H:%M")

class Rating(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='ratings')
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['user', 'book']
        indexes = [
            models.Index(fields=['user', 'book']),
        ]

    def __str__(self):
        return f"{self.user} rated {self.book}: {self.rating}"
