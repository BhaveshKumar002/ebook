from django.contrib import admin
from .models import Book

@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'category', 'price', 'book_type', 'is_active')
    search_fields = ('title', 'author', 'category')
    list_filter = ('book_type', 'is_active', 'category')
