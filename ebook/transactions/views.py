from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from books.models import Book
from .models import Payment, Purchase, Library, Rating
from subscriptions.models import Subscription
from decimal import Decimal
from django.db.models import Avg, Count

@login_required
def purchase_book(request, book_id):
    book = get_object_or_404(Book, pk=book_id)
    
    # Check if already purchased
    if Purchase.objects.filter(user=request.user, book=book).exists():
        return redirect('book_detail', book_id=book.id)
    
    
    if request.method == 'POST':
        # Calculate Price with Subscription Discount
        price_to_pay = book.final_price
        active_sub = Subscription.objects.filter(user=request.user, is_active=True).select_related('plan').first()
        if active_sub and active_sub.plan.book_discount_percentage > 0:
            multiplier = Decimal(1) - (Decimal(active_sub.plan.book_discount_percentage) / Decimal(100))
            price_to_pay = round(price_to_pay * multiplier, 2)
            
        # Create Payment
        payment = Payment.objects.create(
            user=request.user,
            amount=price_to_pay,
            payment_type='BOOK',
            status='SUCCESS',
            transaction_id=f"DUMMY_TXN_{timezone.now().timestamp()}"
        )
        
        # Create Purchase
        purchase = Purchase.objects.create(
            user=request.user,
            book=book,
            price_paid=price_to_pay
        )
        
        # Create Library (Optional if Purchase implies Library, but adhering to ERD)
        # ERD: Library { id, purchased_books }. 
        # I implemented Library with FK to Purchase.
        Library.objects.create(purchased_books=purchase)
        
        return redirect('read_book', book_id=book.id) # Redirect to read
        
    return render(request, 'transactions/confirm_purchase.html', {'book': book})

import json
from django.http import JsonResponse
from subscriptions.models import Subscription, SubscriptionPlan, SubscriptionPlanPrice
from dateutil.relativedelta import relativedelta

@login_required
def process_payment_api(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            item_type = data.get('item_type')
            item_id = data.get('item_id')
            cycle = data.get('cycle', 'monthly')
            amount = data.get('amount')
            
            user = request.user
            
            # Create Payment Record
            payment = Payment.objects.create(
                 user=user,
                 amount=amount,
                 payment_type=item_type.upper(),
                 status='SUCCESS',
                 transaction_id=f"PAY_TXN_{timezone.now().timestamp()}"
            )
            
            redirect_url = '/auth/profile/' # Default redirect
            
            if item_type == 'subscription':
                plan = SubscriptionPlan.objects.get(pk=item_id)
                
                # Determine duration
                if cycle == 'annual':
                    duration = relativedelta(years=1)
                else:
                    duration = relativedelta(months=1)
                    
                start_date = timezone.now().date()
                end_date = start_date + duration
                
                # Deactivate old subs ? Or just create new one?
                # User Requirement: "Monthly and Yearly". 
                # Let's handle simple overwrite or stacking. Simple: Create new Active, mark others inactive?
                Subscription.objects.filter(user=user).update(is_active=False)
                
                Subscription.objects.create(
                    user=user,
                    plan=plan,
                    start_date=start_date,
                    end_date=end_date,
                    is_active=True
                )
                
                payment.plan = plan.name # Record plan name
                payment.save()
                
                redirect_url = '/auth/profile/'
                
            elif item_type == 'book':
                book = Book.objects.get(pk=item_id)
                
                # Enforce Server-Side Price Calculation (Security + Discount Logic)
                final_price = book.final_price
                
                # Check for Subscription Discount
                active_sub = Subscription.objects.filter(user=user, is_active=True).select_related('plan').first()
                if active_sub and active_sub.plan.book_discount_percentage > 0:
                    multiplier = Decimal(1) - (Decimal(active_sub.plan.book_discount_percentage) / Decimal(100))
                    final_price = round(final_price * multiplier, 2)
                
                # Check duplication?
                if not Purchase.objects.filter(user=user, book=book).exists():
                    purchase = Purchase.objects.create(
                        user=user,
                        book=book,
                        price_paid=final_price # Use authoritative price
                    )
                    # Update payment amount to match what should have been charged
                    payment.amount = final_price 
                    payment.save()
                    
                    Library.objects.create(purchased_books=purchase)
                
                redirect_url = f'/book/{book.id}/' # Redirect back to book
            
            return JsonResponse({'success': True, 'redirect_url': redirect_url})
            
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=400)
            
    return JsonResponse({'success': False, 'message': 'Invalid Method'}, status=405)

from .models import ReadingHistory

@login_required
def record_reading_time(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            book_id = data.get('book_id')
            seconds = int(data.get('seconds', 30))
            
            # Get or Create ReadingHistory
            history, created = ReadingHistory.objects.get_or_create(
                user=request.user,
                book_id=book_id
            )
            
            # Increment time
            history.time_spent_seconds += seconds
            history.save()
            
            return JsonResponse({'success': True, 'total_time': history.time_spent_seconds})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=400)
    return JsonResponse({'success': False}, status=405)

@login_required
def rate_book(request, book_id):
    if request.method == 'POST':
        book = get_object_or_404(Book, pk=book_id)
        rating_val = int(request.POST.get('rating', 0))
        
        if 1 <= rating_val <= 5:
            # Create or Update Rating
            Rating.objects.update_or_create(
                user=request.user,
                book=book,
                defaults={'rating': rating_val}
            )
            
            # Update Cache
            stats = Rating.objects.filter(book=book).aggregate(avg=Avg('rating'), count=Count('id'))
            book.average_rating = stats['avg'] or 0
            book.rating_count = stats['count'] or 0
            book.save()
            
    return redirect('book_detail', book_id=book_id)
