from django.contrib import admin
from .models import SubscriptionPlan, SubscriptionPlanPrice, Subscription

class PriceInline(admin.TabularInline):
    model = SubscriptionPlanPrice
    extra = 1

@admin.register(SubscriptionPlan)
class SubscriptionPlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'description', 'is_active')
    inlines = [PriceInline]

@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ('user', 'plan', 'start_date', 'end_date', 'is_active')
    list_filter = ('is_active', 'plan')
