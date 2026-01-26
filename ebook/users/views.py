from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.contrib.auth.decorators import login_required
from django.urls import reverse_lazy
from django.views.generic.edit import CreateView
from .forms import CustomUserCreationForm, UserUpdateForm
from transactions.models import Library, Purchase, ReadingHistory
from subscriptions.models import Subscription
from django.utils import timezone
from django.contrib.auth import update_session_auth_hash
from django.contrib import messages
from django.db.models import Q

class RegisterView(CreateView):
    form_class = CustomUserCreationForm
    template_name = 'auth/register.html'
    success_url = reverse_lazy('home')

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        return redirect('home')

class CustomLoginView(LoginView):
    template_name = 'auth/login.html'
    redirect_authenticated_user = True

@login_required
def profile(request):
    # Handle Profile Update and Password Change
    if request.method == 'POST':
        form = UserUpdateForm(request.POST, request.FILES, instance=request.user)
        
        # Check if password fields are filled
        old_password = request.POST.get('old_password')
        new_password1 = request.POST.get('new_password1')
        new_password2 = request.POST.get('new_password2')
        
        password_change_attempted = old_password or new_password1 or new_password2
        
        if password_change_attempted:
            # Validate password change
            if not old_password or not new_password1 or not new_password2:
                messages.error(request, 'Please fill all password fields to change your password.')
            elif not request.user.check_password(old_password):
                messages.error(request, 'Current password is incorrect.')
            elif new_password1 != new_password2:
                messages.error(request, 'New passwords do not match.')
            elif len(new_password1) < 8:
                messages.error(request, 'Password must be at least 8 characters long.')
            else:
                # Update password
                request.user.set_password(new_password1)
                request.user.save()
                update_session_auth_hash(request, request.user)
                messages.success(request, 'Password changed successfully!')
        
        # Update profile if form is valid
        if form.is_valid():
            form.save()
            if not password_change_attempted:
                messages.success(request, 'Profile updated successfully!')
            return redirect('profile')
    else:
        form = UserUpdateForm(instance=request.user)

    # Purchases
    purchases = Purchase.objects.filter(user=request.user).select_related('book')
    
    # Subscriptions & User Type
    active_sub = Subscription.objects.filter(user=request.user, is_active=True, end_date__gte=timezone.now().date()).first()
    
    user_type = "Free User"
    days_remaining = 0
    progress_percentage = 0
    
    if active_sub:
        user_type = f"{active_sub.plan.name} User"
        if active_sub.plan.name == 'PRO_PLUS':
             user_type = "Pro Plus User"
        
        # Calculate days remaining and progress
        today = timezone.now().date()
        days_remaining = (active_sub.end_date - today).days
        
        # Calculate Percentage
        total_days = (active_sub.end_date - active_sub.start_date).days
        if total_days > 0:
            # User wants "depleting" bar (Time Remaining)
            # So start at 100% (Full time) -> 0% (No time)
            progress_percentage = (days_remaining / total_days) * 100
        else:
            progress_percentage = 0 # Expired
    
    # Reading History
    # Show active books OR purchased books. Hide inactive (delisted) books.
    purchased_book_ids = Purchase.objects.filter(user=request.user).values_list('book_id', flat=True)
    history = ReadingHistory.objects.filter(user=request.user).filter(
        Q(book__is_active=True) | Q(book_id__in=purchased_book_ids)
    ).select_related('book').order_by('-updated_at')
    
    context = {
        'form': form,
        'purchases': purchases,
        'user_type': user_type,
        'active_subscription': active_sub,
        'days_remaining': days_remaining,
        'progress_percentage': progress_percentage,
        'history': history,
    }
    return render(request, 'users/profile.html', context)

from django.contrib.auth import update_session_auth_hash
from django.contrib import messages

@login_required
def change_password(request):
    if request.method == 'POST':
        old_password = request.POST.get('old_password')
        new_password1 = request.POST.get('new_password1')
        new_password2 = request.POST.get('new_password2')
        
        # Check if current password is correct
        if not request.user.check_password(old_password):
            messages.error(request, 'Current password is incorrect.')
            return redirect('profile')
        
        # Check if new passwords match
        if new_password1 != new_password2:
            messages.error(request, 'New passwords do not match.')
            return redirect('profile')
        
        # Check password length
        if len(new_password1) < 8:
            messages.error(request, 'Password must be at least 8 characters long.')
            return redirect('profile')
        
        # Update password
        request.user.set_password(new_password1)
        request.user.save()
        
        # Keep user logged in after password change
        update_session_auth_hash(request, request.user)
        
        messages.success(request, 'Password changed successfully!')
        return redirect('profile')
    
    return redirect('profile')

# Fake Gmail Inbox View
from users.models import FakeEmail

def fake_gmail_inbox(request):
    emails = FakeEmail.objects.all()
    return render(request, 'users/fake_gmail.html', {'emails': emails})

def fake_gmail_view_email(request, email_id):
    email = FakeEmail.objects.get(id=email_id)
    email.is_read = True
    email.save()
    return render(request, 'users/fake_gmail_view.html', {'email': email})

from admin_dashboard.models import BanAppeal
from django.contrib import messages

@login_required
def appeal_ban(request):
    if request.method == 'POST':
        reason = request.POST.get('appeal_reason')
        if reason:
            from datetime import timedelta
            now = timezone.now()
            
            # Check latest appeal status
            latest_appeal = BanAppeal.objects.filter(user=request.user).order_by('-created_at').first()
            
            # If user has been re-banned, ignore appeals from BEFORE the current ban
            if latest_appeal and request.user.last_banned_at:
                if latest_appeal.created_at < request.user.last_banned_at:
                    latest_appeal = None
            
            allow_new_appeal = True
            
            if latest_appeal:
                if latest_appeal.status == 'pending':
                    # Block if pending < 2 days
                    if latest_appeal.created_at > now - timedelta(days=2):
                        allow_new_appeal = False
                        messages.warning(request, 'You already have a recently pending appeal.')
                elif latest_appeal.status == 'rejected':
                    # Block if rejected < 7 days
                    if latest_appeal.reviewed_at and latest_appeal.reviewed_at > now - timedelta(days=7):
                        allow_new_appeal = False
                        messages.error(request, 'You must wait 1 week after a rejection to appeal again.')
            
            if allow_new_appeal:
                # Create NEW appeal
                BanAppeal.objects.create(user=request.user, reason=reason)
                messages.success(request, 'Your appeal has been submitted for review.')
    
    # Redirect back to banned page (via middleware interception of home)
    return redirect('home')
