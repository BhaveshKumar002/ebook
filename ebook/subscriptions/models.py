from django.db import models
from django.conf import settings
from books.models import Book

class SubscriptionPlan(models.Model):
    class DiscountMode(models.TextChoices):
        MANUAL = 'MANUAL', 'Manual'
        SCHEDULED = 'SCHEDULED', 'Time Period'

    name = models.CharField(max_length=50)
    description = models.TextField()
    features = models.TextField(blank=True, help_text="Comma-separated list of features")
    is_active = models.BooleanField(default=True)
    
    # Pricing fields
    base_monthly_price = models.DecimalField(max_digits=10, decimal_places=2, default=9.99)
    base_annual_price = models.DecimalField(max_digits=10, decimal_places=2, default=99.99)
    
    # Monthly Discount
    monthly_discount = models.IntegerField(default=0, help_text="Monthly discount percentage (0-100)")
    monthly_discount_mode = models.CharField(max_length=20, choices=DiscountMode.choices, default=DiscountMode.MANUAL)
    monthly_discount_start_date = models.DateField(null=True, blank=True)
    monthly_discount_end_date = models.DateField(null=True, blank=True)
    
    # Annual Discount
    annual_discount = models.IntegerField(default=0, help_text="Annual discount percentage (0-100)")
    annual_discount_mode = models.CharField(max_length=20, choices=DiscountMode.choices, default=DiscountMode.MANUAL)
    annual_discount_start_date = models.DateField(null=True, blank=True)
    annual_discount_end_date = models.DateField(null=True, blank=True)
    
    book_discount_percentage = models.IntegerField(default=0, help_text="Discount for paid books (0-100)")

    def __str__(self):
        return self.name

    @property
    def feature_list(self):
        if self.features:
             return [f.strip() for f in self.features.split(',') if f.strip()]
        return []
    
    @property
    def is_monthly_discount_active(self):
        """Check if monthly discount is active"""
        from django.utils import timezone
        
        if self.monthly_discount <= 0:
            return False
            
        if self.monthly_discount_mode == self.DiscountMode.MANUAL:
            return True
            
        if self.monthly_discount_mode == self.DiscountMode.SCHEDULED:
            if self.monthly_discount_start_date and self.monthly_discount_end_date:
                now = timezone.now().date()
                if self.monthly_discount_start_date <= now <= self.monthly_discount_end_date:
                    return True
        return False

    @property
    def final_monthly_price(self):
        """Calculate final monthly price after discount"""
        from decimal import Decimal
        
        if self.is_monthly_discount_active:
            discount_multiplier = Decimal(1) - (Decimal(self.monthly_discount) / Decimal(100))
            return round(self.base_monthly_price * discount_multiplier, 2)
        return self.base_monthly_price

    @property
    def is_annual_discount_active(self):
        """Check if annual discount is active"""
        from django.utils import timezone
        
        if self.annual_discount <= 0:
            return False
            
        if self.annual_discount_mode == self.DiscountMode.MANUAL:
            return True
            
        if self.annual_discount_mode == self.DiscountMode.SCHEDULED:
            if self.annual_discount_start_date and self.annual_discount_end_date:
                now = timezone.now().date()
                if self.annual_discount_start_date <= now <= self.annual_discount_end_date:
                    return True
        return False
    
    @property
    def final_annual_price(self):
        """Calculate final annual price after discount"""
        from decimal import Decimal

        if self.is_annual_discount_active:
            discount_multiplier = Decimal(1) - (Decimal(self.annual_discount) / Decimal(100))
            return round(self.base_annual_price * discount_multiplier, 2)
        return self.base_annual_price

class SubscriptionPlanPrice(models.Model):
    class BillingCycle(models.TextChoices):
        MONTHLY = 'MONTHLY', 'Monthly'
        ANNUAL = 'ANNUAL', 'Annual'

    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.CASCADE, related_name='prices')
    billing_cycle = models.CharField(max_length=20, choices=BillingCycle.choices)
    price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.plan.name} - {self.billing_cycle} - {self.price}"

class SubscriptionBooks(models.Model):
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.CASCADE)
    book = models.ForeignKey(Book, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.plan.name} - {self.book.title}"

class Subscription(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='subscriptions')
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.CASCADE)
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.user.username} - {self.plan.name}"

    def get_billing_cycle_display(self):
        duration = self.end_date - self.start_date
        if duration.days > 360:
            return "Annually"
        return "Monthly"

class SubscriptionConfig(models.Model):
    monthly_price = models.DecimalField(max_digits=10, decimal_places=2, default=9.99)
    annual_price = models.DecimalField(max_digits=10, decimal_places=2, default=99.99)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    
    class Meta:
        verbose_name = 'Subscription Configuration'
        verbose_name_plural = 'Subscription Configuration'
    
    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)
    
    def delete(self, *args, **kwargs):
        pass
    
    @classmethod
    def get_config(cls):
        config, created = cls.objects.get_or_create(pk=1)
        return config
    
    def __str__(self):
        return f"Subscription Pricing (Monthly: ${self.monthly_price}, Annual: ${self.annual_price})"
