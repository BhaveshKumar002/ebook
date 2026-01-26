from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import timedelta
from .models import SubscriptionPlan, Subscription, SubscriptionPlanPrice
from transactions.models import Payment
from django.db.models import Count, Q

@login_required
def plans(request):
    # Get all active plans
    plans = SubscriptionPlan.objects.filter(is_active=True).annotate(
        active_subs_count=Count('subscription', filter=Q(subscription__is_active=True))
    ).order_by('base_monthly_price')
    
    # Determine the most popular plan (highest active subs count)
    # Fallback to PRO_PLUS or highest price if no subscriptions yet? 
    # For now, strictly usages. If tie or 0, just pick the one with highest count (which might be 0).
    # To avoid showing it essentially randomly when 0, we can check if count > 0.
    
    most_popular_plan = plans.order_by('-active_subs_count').first()
    most_popular_plan_id = most_popular_plan.id if most_popular_plan else None

    # Optional: If you only want to show it if there's at least 1 sub, add check:
    # if most_popular_plan and most_popular_plan.active_subs_count == 0:
    #     most_popular_plan_id = None # Or keep a default
    
    return render(request, 'subscriptions/pricing.html', {
        'plans': plans,
        'most_popular_plan_id': most_popular_plan_id
    })

@login_required
def subscribe(request, plan_id):
    plan = get_object_or_404(SubscriptionPlan, pk=plan_id)
    
    if request.method == 'POST':
        # Get billing cycle from POST
        billing_cycle = request.POST.get('billing_cycle', 'MONTHLY')
        
        # Use final prices from plan (after discount)
        if billing_cycle == 'MONTHLY':
            amount = plan.final_monthly_price
        else:
            amount = plan.final_annual_price
        
        # Create Payment Record
        payment = Payment.objects.create(
            user=request.user,
            amount=amount,
            payment_type='SUBSCRIPTION',
            status='SUCCESS', # Dummy success
            plan=plan.name,
            transaction_id=f"DUMMY_TXN_{timezone.now().timestamp()}"
        )
        
        # Create Subscription
        # End date logic: +30 days or +365 days
        days = 365 if billing_cycle == 'ANNUAL' else 30
        
        Subscription.objects.create(
            user=request.user,
            plan=plan,
            start_date=timezone.now().date(),
            end_date=timezone.now().date() + timedelta(days=days),
            is_active=True
        )
        
        return redirect('home') # Or success page
        
    # Confirmation Page (Accessing via GET to confirm)
    # For now, just render plans if GET, or simple confirm
    return render(request, 'subscriptions/confirm_subscription.html', {'plan': plan})
