from django.shortcuts import render, get_object_or_404, redirect
from django.http import Http404
from decimal import Decimal
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from .models import Book, HomePage
from .utils import can_read_book
from transactions.models import ReadingHistory, Rating
from subscriptions.models import Subscription
from django.db.models import Count, Q
from django.db.models.functions import Lower  # Import Lower
from django.core.paginator import Paginator

def book_list(request, list_type=None, category_name=None):
    books = Book.objects.filter(is_active=True).order_by('-created_at')
    title = "Library"

    # Filter by list_type
    if list_type == 'trending':
        # Reuse logic from home view or simplified version
        title = "Trending Books"
        # For now, just sort by popularity if possible, or fallback
    elif list_type == 'most-read':
        title = "Most Read"
    elif list_type == 'free':
        books = books.filter(book_type='FREE')
        title = "Free Books"
    elif list_type == 'seasonal':
        books = books.filter(book_type='SEASONAL')
        title = "Seasonal Picks"
    elif list_type == 'romance':
         books = books.filter(category__icontains='Romance')
         title = "Romance"
    elif list_type == 'scifi':
         books = books.filter(category__icontains='Sci-Fi')
         title = "Sci-Fi & Fantasy"
    elif list_type == 'mystery':
         books = books.filter(category__icontains='Mystery')
         title = "Mystery & Thrillers"
    elif list_type == 'intense':
         title = "Intense Stories"
         # specific logic
    elif list_type == 'category' and category_name:
        books = books.filter(category__iexact=category_name)
        title = f"{category_name} Books"

    # Filter by category if provided in query param (legacy support or combination)
    category_slug = request.GET.get('category')
    if category_slug:
        books = books.filter(category__iexact=category_slug)
        title = f"{category_slug} Books"
        
    # Search
    from ebook.search_utils import get_weighted_search_results
    query = request.GET.get('q')
    if query:
        books = get_weighted_search_results(books, query, {'title': 10, 'author': 2, 'category': 1})
        title = f"Search: {query}"

    # Sort
    sort_by = request.GET.get('sort')
    
    if sort_by == 'title':
        books = books.order_by(Lower('title'))
    elif sort_by == '-title':
        books = books.order_by(Lower('title').desc())
    elif sort_by == 'price':
        books = books.order_by('price')
    elif sort_by == '-price':
        books = books.order_by('-price')
    elif sort_by == 'created_at':
        books = books.order_by('created_at')
    elif sort_by == '-created_at':
        books = books.order_by('-created_at')
    elif not query:
        # Default sort only if NOT searching (Search uses relevance by default)
        books = books.order_by('-created_at')
    
    # Pagination
    paginator = Paginator(books, 25)  # Show 25 books per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'books': page_obj,
        'title': title,
    }
    return render(request, 'books/book_list.html', context)

def home(request):
    # 1. Trending Now: Weighted Score (Reads + Time)
    # Score = (Unique Users * 10) + (Total Minutes Read)
    from django.db.models import Sum, F
    from django.db.models.functions import Coalesce
    
    last_month = timezone.now() - timezone.timedelta(days=30)
    
    trending_qs = ReadingHistory.objects.filter(updated_at__gte=last_month).values('book').annotate(
        reader_count=Count('user', distinct=True),
        total_time=Coalesce(Sum('time_spent_seconds'), 0)
    ).annotate(
        score=F('reader_count') * 10 + (F('total_time') / 60.0)
    ).order_by('-score')
    
    trending_ids = [item['book'] for item in trending_qs[:15]]
    trending_books = Book.objects.filter(id__in=trending_ids, is_active=True).exclude(book_type='SEASONAL')
    
    # Preserve order manually
    books_dict = {b.id: b for b in trending_books}
    trending_books = [books_dict[bid] for bid in trending_ids if bid in books_dict]
    
    # Fallback
    if not trending_books:
         trending_books = Book.objects.filter(is_active=True).exclude(book_type='SEASONAL').order_by('-created_at')[:10]

    # 2. Most Read: Most users have it in history, EXCLUDING Seasonal
    most_read_qs = ReadingHistory.objects.values('book').annotate(reader_count=Count('user', distinct=True)).order_by('-reader_count')
    most_read_ids = [item['book'] for item in most_read_qs[:15]] 
    most_read_books = Book.objects.filter(id__in=most_read_ids, is_active=True).exclude(book_type='SEASONAL')[:10]
    
    # 3. Categories logic
    categories_list = Book.objects.exclude(category__isnull=True).exclude(category__exact='').values_list('category', flat=True).distinct()
    books_by_category = {}
    for cat in categories_list:
        if not cat: continue 
        books = Book.objects.filter(category=cat, is_active=True)[:15]
        if books:
            books_by_category[cat] = books
    
    featured_books = [hp.book for hp in HomePage.objects.all()]
    if not featured_books:
        featured_books = Book.objects.filter(is_active=True).exclude(book_type='SEASONAL')[:5] 

    # Reading history for "Continue Reading" shelf (Personal)
    continue_reading = []
    if request.user.is_authenticated:
        continue_reading = ReadingHistory.objects.filter(user=request.user).select_related('book').order_by('-updated_at')[:5]

    # Restore Free and Seasonal collections explicitly
    free_books = Book.objects.filter(book_type='FREE', is_active=True)[:30] 
    seasonal_books = Book.objects.filter(book_type='SEASONAL', is_active=True)[:30]
    
    # "Intense Stories" - Books with high page count or specific categories? 
    # Let's map it to "Adventure" or "Mystery" if available, or just random high-priced books?
    # User had "intense_books", let's filter by a category if it exists, otherwise just some random others.
    # Safe bet: Filter by a category like 'Mystery' or 'Thriller' OR just exclude others.
    # Let's grab some books that are NOT in trending to ensure variety.
    intense_books = Book.objects.filter(is_active=True).exclude(id__in=[b.id for b in trending_books])[:10]

    # 6. New Arrivals (Latest 10)
    new_arrivals = Book.objects.filter(is_active=True).order_by('-created_at')[:10]
    
    # 7. Budget Friendly (Price < $10, Paid)
    budget_books = Book.objects.filter(is_active=True, price__gt=0, price__lt=10).order_by('price')[:10]

    # 8. Best Sellers (Most Purchases)
    from transactions.models import Purchase
    best_sellers_ids = Purchase.objects.values('book').annotate(count=Count('book')).order_by('-count')[:10]
    best_sellers = Book.objects.filter(id__in=[b['book'] for b in best_sellers_ids], is_active=True)

    # 9. Specific Categories (Horizontal Rows)
    fantasy_books = Book.objects.filter(category__iexact='Fantasy', is_active=True)[:10]
    horror_books = Book.objects.filter(category__iexact='Horror', is_active=True)[:10]
    romance_books = Book.objects.filter(category__iexact='Romance', is_active=True)[:10]
    mystery_books = Book.objects.filter(category__iexact='Mystery', is_active=True)[:10]
    scifi_books = Book.objects.filter(category__iexact='Sci-Fi', is_active=True)[:10]
    thriller_books = Book.objects.filter(category__iexact='Thriller', is_active=True)[:10]
    history_books = Book.objects.filter(category__iexact='History', is_active=True)[:10]

    return render(request, 'books/home.html', {
        'featured_books': featured_books,
        'trending_books': trending_books,
        'most_read_books': most_read_books,
        'books_by_category': books_by_category,
        'continue_reading': continue_reading,
        'free_books': free_books,
        'seasonal_books': seasonal_books,
        'intense_books': intense_books,
        'new_arrivals': new_arrivals,
        'budget_books': budget_books,
        'best_sellers': best_sellers,
        'fantasy_books': fantasy_books,
        'horror_books': horror_books,
        'romance_books': romance_books,
        'mystery_books': mystery_books,
        'scifi_books': scifi_books,
        'thriller_books': thriller_books,
        'history_books': history_books,
    })
    trending_books = Book.objects.filter(id__in=trending_ids, is_active=True).exclude(book_type='SEASONAL')
    
    # Preserve order manually because filter(id__in) doesn't guarantees it
    books_dict = {b.id: b for b in trending_books}
    trending_books = [books_dict[bid] for bid in trending_ids if bid in books_dict]
    
    # Fallback
    if not trending_books:
         trending_books = Book.objects.filter(is_active=True).exclude(book_type='SEASONAL').order_by('-created_at')[:10]

    # 2. Most Read: Most users have it in history, EXCLUDING Seasonal
    most_read_qs = ReadingHistory.objects.values('book').annotate(reader_count=Count('user', distinct=True)).order_by('-reader_count')
    most_read_ids = [item['book'] for item in most_read_qs[:15]] # Get more candidates to filter
    # Filter IDs to exclude seasonal
    most_read_books = Book.objects.filter(id__in=most_read_ids, is_active=True).exclude(book_type='SEASONAL')[:10]
    
    # 3. Categories logic: Get distinct categories and fetch books for them (Exclude Seasonal and Empty)
    categories_list = Book.objects.exclude(category__isnull=True).exclude(category__exact='').values_list('category', flat=True).distinct()
    books_by_category = {}
    for cat in categories_list:
        if not cat: continue # Double check
        # Include seasonal books in category rows effectively? 
        # User said "missing categories books". 
        # If I show them here, they appear on Home. 
        # Let's keep Home clean but FIX the "See All" view first as that's the drill-down.
        # Include seasonal books in category rows effectively? 
        # User said "missing categories books". 
        # If I show them here, they appear on Home. 
        # Yes, we should show them. Hiding them causes whole categories to disappear if they are 100% seasonal.
        books = Book.objects.filter(category=cat, is_active=True)[:15]
        if books:
            books_by_category[cat] = books
    
    featured_books = [hp.book for hp in HomePage.objects.all()]
    if not featured_books:
        featured_books = Book.objects.filter(is_active=True).exclude(book_type='SEASONAL')[:5] 

    # Reading history for "Continue Reading" shelf (Personal)
    continue_reading = []
    if request.user.is_authenticated:
        continue_reading = ReadingHistory.objects.filter(user=request.user).select_related('book').order_by('-updated_at')[:5]

    # Restore Free and Seasonal collections explicitly
    free_books = Book.objects.filter(book_type='FREE', is_active=True)[:30] # Increased limit
    seasonal_books = Book.objects.filter(book_type='SEASONAL', is_active=True)[:20]

    intense_books = Book.objects.filter(is_active=True).exclude(book_type='SEASONAL').order_by('?')[:15]
    
    # New Thematic Sections
    romance_books = Book.objects.filter(category__in=['Romance', 'Drama', 'Fiction'], is_active=True).order_by('?')[:15]
    scifi_books = Book.objects.filter(category__in=['Sci-Fi', 'Science Fiction', 'Fantasy'], is_active=True).order_by('?')[:15]
    mystery_books = Book.objects.filter(category__in=['Mystery', 'Thriller', 'Horror'], is_active=True).order_by('?')[:15]

    context = {
        'featured_books': featured_books,
        'trending_books': trending_books,
        'most_read_books': most_read_books,
        'free_books': free_books,
        'seasonal_books': seasonal_books,
        'intense_books': intense_books,
        'romance_books': romance_books,
        'scifi_books': scifi_books,
        'mystery_books': mystery_books,
        'categories': books_by_category,
        'continue_reading': continue_reading, 
    }
    return render(request, 'books/home.html', context)

from transactions.models import Comment

def book_detail(request, book_id):
    try:
        book = Book.objects.get(pk=book_id)
    except Book.DoesNotExist:
        return render(request, '404.html', status=404)
    
    # Check if user explicitly OWNS the book (purchased)
    has_purchased = False
    
    # User Rating
    user_rating = 0
    
    if request.user.is_authenticated:
        from transactions.models import Purchase
        has_purchased = Purchase.objects.filter(user=request.user, book=book).exists()
        
        rating_obj = Rating.objects.filter(user=request.user, book=book).first()
        if rating_obj:
            user_rating = rating_obj.rating

    # Access Control for Delisted Books
    if not book.is_active:
        is_staff = request.user.is_staff
        if not is_staff and not has_purchased:
            return render(request, '404.html', status=404)

    if request.method == 'POST' and request.user.is_authenticated:
        if 'comment_text' in request.POST:
            Comment.objects.create(
                user=request.user,
                book=book,
                comment_text=request.POST['comment_text'],
                is_approved=True # Auto-approve for demo
            )
            return redirect('book_detail', book_id=book.id)

    can_read = can_read_book(request.user, book)

    # Calculate Wait Time for PRO users (if can_read is False)
    wait_days_remaining = None
    comments = Comment.objects.filter(book=book, is_approved=True).order_by('-created_at')
    
    # Calculate Discount
    discount_percentage = 0
    discounted_price = book.final_price
    
    if request.user.is_authenticated:
        active_sub = Subscription.objects.filter(user=request.user, is_active=True).select_related('plan').first()
        if active_sub and active_sub.plan.book_discount_percentage > 0:
             discount_percentage = active_sub.plan.book_discount_percentage
             factor = Decimal(1) - (Decimal(discount_percentage) / Decimal(100))
             discounted_price = round(discounted_price * factor, 2)

    if not can_read and request.user.is_authenticated:
        # Check if they are a PRO user blocked by the 15-day rule
        active_sub = Subscription.objects.filter(user=request.user, is_active=True, end_date__gte=timezone.now().date()).first()
        if active_sub and active_sub.plan.name == 'PRO':
            days_since_creation = (timezone.now() - book.created_at).days
            if days_since_creation < 15:
                wait_days_remaining = 15 - days_since_creation

    has_read = False
    if request.user.is_authenticated:
        has_read = ReadingHistory.objects.filter(user=request.user, book=book).exists()

    related_books = Book.objects.filter(category=book.category, is_active=True).exclude(id=book.id).order_by('?')[:5]

    context = {
        'book': book, 
        'can_read': can_read,
        'has_read': has_read,
        'has_purchased': has_purchased,
        'comments': comments,
        'wait_days_remaining': wait_days_remaining,
        'discounted_price': discounted_price,
        'discount_percentage': discount_percentage,
        'user_rating': user_rating,
        'related_books': related_books,
    }
    return render(request, 'books/book_detail.html', context)

def read_book(request, book_id):
    try:
        book = Book.objects.get(pk=book_id)
    except Book.DoesNotExist:
        return render(request, '404.html', status=404)
    
    # Access Control for Delisted Books
    if not book.is_active:
        allow_access = False
        if request.user.is_authenticated:
            if request.user.is_staff:
                allow_access = True
            else:
                from transactions.models import Purchase
                if Purchase.objects.filter(user=request.user, book=book).exists():
                    allow_access = True
        
        if not allow_access:
            return render(request, '404.html', status=404)
    
    if not can_read_book(request.user, book):
        if not request.user.is_authenticated:
             return redirect('login')
        return redirect('book_detail', book_id=book.id)
        
    # Get or Create Reading History (Only for logged in users)
    history = None
    if request.user.is_authenticated:
        history, created = ReadingHistory.objects.get_or_create(user=request.user, book=book)
        history.save() # Update updated_at timestamp
    
    return render(request, 'books/read.html', {'book': book, 'history': history})

from django.db.models import Q

def search(request):
    """
    Legacy search view redirecting to the main book_list with search logic.
    """
    query = request.GET.get('q', '')
    if query:
        url = reverse('book_list') + f'?q={query}'
        return redirect(url)
    return redirect('book_list')

def category_list(request):
    """View to list all available categories"""
    categories = Book.objects.exclude(category__isnull=True).exclude(category__exact='').values_list('category', flat=True).distinct().order_by('category')
    return render(request, 'books/category_list.html', {'categories': categories})
@login_required
def rate_book(request, book_id):
    if request.method == 'POST':
        book = get_object_or_404(Book, pk=book_id)
        
        # Verify user has actually opened/read the book
        has_read = ReadingHistory.objects.filter(user=request.user, book=book).exists()
        if not has_read:
            messages.error(request, "You must open and read the book at least once to rate it.")
            return redirect('book_detail', book_id=book.id)

        rating_val = int(request.POST.get('rating', 0))
        
        if 1 <= rating_val <= 5:
            Rating.objects.update_or_create(
                user=request.user,
                book=book,
                defaults={'rating': rating_val}
            )
            # Update Book Aggregates
            avg = book.ratings.aggregate(Avg('rating'))['rating__avg']
            count = book.ratings.count()
            book.average_rating = round(avg, 2) if avg else 0
            book.rating_count = count
            book.save()
            
            messages.success(request, 'Thank you for rating this book!')
        else:
            messages.error(request, 'Invalid rating value.')
            
        return redirect('book_detail', book_id=book.id)
    return redirect('home')
