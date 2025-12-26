# views.py
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json

@csrf_exempt
def payment_webhook(request):
    print("🎯 WEBHOOK RECEIVED!")
    print("=== HEADERS ===")
    for key, value in request.headers.items():
        print(f"{key}: {value}")
    
    print("=== BODY ===")
    try:
        if request.body:
            body = json.loads(request.body)
            print(json.dumps(body, indent=2))
        else:
            print("Empty body")
    except:
        print("Raw body:", request.body)
    
    print("=== METHOD ===")
    print(f"Method: {request.method}")
    
    print("✅ WEBHOOK LOGGED SUCCESSFULLY")
    
    return JsonResponse({
        "status": "success", 
        "message": "Webhook received by Django",
        "received_at": "now"  # Add datetime if needed
    })