from django.db import models

class Book(models.Model):
    class BookType(models.TextChoices):
        FREE = 'FREE', 'Free'
        PAID = 'PAID', 'Paid'
        SEASONAL = 'SEASONAL', 'Seasonal'

    class DiscountMode(models.TextChoices):
        MANUAL = 'MANUAL', 'Manual'
        SCHEDULED = 'SCHEDULED', 'Time Period'

    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255)
    description = models.TextField()
    category = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    discount_percentage = models.IntegerField(default=0, help_text="Discount percentage (0-100)")
    
    # New Discount Logic
    # New Discount Logic
    discount_mode = models.CharField(max_length=20, choices=DiscountMode.choices, default=DiscountMode.MANUAL)
    discount_start_date = models.DateField(null=True, blank=True)
    discount_end_date = models.DateField(null=True, blank=True)

    book_type = models.CharField(max_length=20, choices=BookType.choices)
    
    # Rating Cache
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    rating_count = models.IntegerField(default=0)

    @property
    def is_discount_active(self):
        """Check if discount is currently active"""
        from django.utils import timezone
        
        if self.discount_percentage <= 0:
            return False
            
        if self.discount_mode == self.DiscountMode.MANUAL:
            return True
            
        if self.discount_mode == self.DiscountMode.SCHEDULED:
            if self.discount_start_date and self.discount_end_date:
                now = timezone.now().date()
                if self.discount_start_date <= now <= self.discount_end_date:
                    return True
        return False

    @property
    def final_price(self):
        """Calculate final price after discount"""
        from decimal import Decimal
        
        if self.is_discount_active:
            discount_multiplier = Decimal(1) - (Decimal(self.discount_percentage) / Decimal(100))
            return round(self.price * discount_multiplier, 2)
        return self.price
    is_active = models.BooleanField(default=True)
    season_start_date = models.DateField(null=True, blank=True)
    season_end_date = models.DateField(null=True, blank=True)
    cover_image = models.ImageField(upload_to='covers/', blank=True, null=True)
    file = models.FileField(upload_to='books/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class HomePage(models.Model):
    # ERD Table Home_page { id int, book_id int }
    # Ref: "books"."id" < "Home_page"."id" (Wait, book.id < homepage.id? or Homepage is list of books?)
    # "Ref: 'books'.'id' < 'Home_page'.'id'" usually means Home_page.id refers to books.id? 
    # Or "Home_page"."book_id" > "books"."id".
    # User said: "Table Home_page{ id int, book_id int }"
    # I'll implement as a generic slider/featured list.
    book = models.ForeignKey(Book, on_delete=models.CASCADE)

    def __str__(self):
        return f"Home Page Feature: {self.book.title}"
