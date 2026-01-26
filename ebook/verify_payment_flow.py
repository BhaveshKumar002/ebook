import sys
import json
from django.contrib.auth import get_user_model
from django.test import Client
from subscriptions.models import SubscriptionPlan, SubscriptionPlanPrice, Subscription

User = get_user_model()

def log(msg):
    print(msg)
    try:
        with open('verify_log.txt', 'a', encoding='utf-8') as f:
            f.write(msg + '\n')
    except Exception:
        pass

def run_test():
    try:
        open('verify_log.txt', 'w').close()
    except Exception:
        pass
        
    log("--- Starting Payment Gateway Verification ---")
    
    # 1. Setup Data
    username = "test_verifier"
    password = "password123"
    
    if not User.objects.filter(username=username).exists():
        user = User.objects.create_user(username=username, email="test@example.com", password=password)
        log(f"✅ Created test user: {username}")
    else:
        user = User.objects.get(username=username)
        user.set_password(password)
        user.save()
        log(f"ℹ️ Used existing user: {username}")
        
    # Ensure Plans Exist
    plan, created = SubscriptionPlan.objects.get_or_create(name='PRO', defaults={'description': 'Test Plan'})
    if created:
        SubscriptionPlanPrice.objects.create(plan=plan, billing_cycle='MONTHLY', price=10.00)
        log("✅ Created Test Subscription Plan")
    else:
        log("ℹ️ Found Test Subscription Plan")

    # 2. Test Client Login
    client = Client()
    if client.login(username=username, password=password):
        log("✅ Client Login Successful")
    else:
        log("❌ Client Login Failed")
        return

    # 3. Simulate Payment API Call (Subscription)
    log("\n--- Testing Payment API (Subscription) ---")
    payload = {
        'item_type': 'subscription',
        'item_id': plan.id,
        'cycle': 'monthly',
        'amount': '10.00'
    }
    
    try:
        response = client.post(
            '/transactions/api/process-payment/',
            data=json.dumps(payload),
            content_type='application/json',
            HTTP_HOST='127.0.0.1:8000'
        )
        
        if response.status_code == 200:
            log("✅ API Response: 200 OK")
            data = response.json()
            if data['success']:
                log(f"✅ Payment Success. Redirect URL: {data['redirect_url']}")
            else:
                log(f"❌ Payment Failed Logic: {data}")
        else:
            log(f"❌ API Request Failed: {response.status_code}")
            log(f"Response Content: {response.content.decode('utf-8')}")

        # 4. Verify DB State
        active_sub = Subscription.objects.filter(user=user, is_active=True).first()
        if active_sub and active_sub.plan == plan:
            log(f"✅ VERIFIED: Active Subscription found for {user.username} - {active_sub.plan.name}")
            log(f"   Start: {active_sub.start_date}, End: {active_sub.end_date}")
        else:
            log("❌ VERIFICATION FAILED: No active subscription found in DB")

    except Exception as e:
        log(f"❌ TEST EXCEPTION: {e}")

    log("\n--- Verification Complete ---")

if __name__ == "__main__":
    run_test()
