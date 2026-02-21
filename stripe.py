import stripe
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.contrib import messages
from django_ratelimit.decorators import ratelimit
from .models import Payment, Contact
from .forms import ContactForm
from .utils import send_admin_notification, send_auto_reply, generate_pdf_receipt, send_payment_receipt

stripe.api_key = settings.STRIPE_SECRET_KEY

# Home page
def home(request):
    return render(request, 'home.html')

def about(request):
    return render(request, 'about.html')

def testimonials(request):
    testimonials = Testimonial.objects.filter(is_active=True)
    return render(request, 'testimonials.html', {'testimonials': testimonials})

# Contact form with rate limiting
@ratelimit(key='ip', rate='5/h', method='POST', block=True)
def contact(request):
    if request.method == 'POST':
        form = ContactForm(request.POST, request.FILES)
        if form.is_valid():
            contact = form.save()
            # Send emails
            send_admin_notification(contact)
            send_auto_reply(contact)
            messages.success(request, 'Your message has been sent. We will get back to you soon.')
            return redirect('contact')
    else:
        form = ContactForm()
    return render(request, 'contact.html', {'form': form})

# Payment page (shows form to collect name, email, amount)
def payment_page(request):
    return render(request, 'payment.html', {
        'stripe_publishable_key': settings.STRIPE_PUBLISHABLE_KEY
    })

# API endpoint to create PaymentIntent
@require_POST
def create_payment_intent(request):
    import json
    data = json.loads(request.body)
    amount = int(float(data['amount']) * 100)  # in paise
    client_name = data['client_name']
    client_email = data['client_email']

    # Create PaymentIntent
    intent = stripe.PaymentIntent.create(
        amount=amount,
        currency='inr',
        receipt_email=client_email,
        metadata={'client_name': client_name}
    )

    # Save payment record in DB
    payment = Payment.objects.create(
        client_name=client_name,
        client_email=client_email,
        amount=amount / 100,
        stripe_payment_intent_id=intent.id,
        status='pending'
    )

    return JsonResponse({'clientSecret': intent.client_secret})

# Stripe webhook (confirms payment success)
@csrf_exempt
@require_POST
def stripe_webhook(request):
    payload = request.body
    sig_header = request.META['HTTP_STRIPE_SIGNATURE']
    event = None

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        return HttpResponse(status=400)
    except stripe.error.SignatureVerificationError:
        return HttpResponse(status=400)

    if event['type'] == 'payment_intent.succeeded':
        payment_intent = event['data']['object']
        # Find payment in DB
        try:
            payment = Payment.objects.get(stripe_payment_intent_id=payment_intent['id'])
            payment.status = 'succeeded'
            payment.save()

            # Generate PDF receipt
            pdf_path = generate_pdf_receipt(payment)
            payment.pdf_receipt = f'receipts/{os.path.basename(pdf_path)}'
            payment.save()

            # Email receipt to client
            send_payment_receipt(payment, pdf_path)
        except Payment.DoesNotExist:
            pass

    return HttpResponse(status=200)