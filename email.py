import os
from django.core.mail import EmailMessage
from django.conf import settings
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from io import BytesIO

def send_admin_notification(contact):
    """Email admin with contact details and resume attachment."""
    subject = f"New Contact from {contact.name}"
    body = f"""
    Name: {contact.name}
    Email: {contact.email}
    Profession: {contact.profession}
    Message: {contact.message}
    """
    email = EmailMessage(
        subject,
        body,
        settings.DEFAULT_FROM_EMAIL,
        [settings.ADMIN_EMAIL],
    )
    # Attach the resume file
    if contact.resume:
        email.attach_file(contact.resume.path)
    email.send()

def send_auto_reply(contact):
    """Send thank-you email to the client."""
    subject = "Thank you for contacting Job Consultancy"
    body = f"""
    Dear {contact.name},

    Thank you for reaching out. We have received your message and will get back to you as soon as possible.

    Best regards,
    Job Consultancy Team
    """
    email = EmailMessage(
        subject,
        body,
        settings.DEFAULT_FROM_EMAIL,
        [contact.email],
    )
    email.send()

def generate_pdf_receipt(payment):
    """Generate PDF receipt and return file path."""
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    p.setFont("Helvetica-Bold", 16)
    p.drawString(1*inch, height - 1*inch, "Transaction Receipt")
    p.setFont("Helvetica", 12)
    p.drawString(1*inch, height - 1.5*inch, f"Name: {payment.client_name}")
    p.drawString(1*inch, height - 1.8*inch, f"Email: {payment.client_email}")
    p.drawString(1*inch, height - 2.1*inch, f"Amount: {payment.currency} {payment.amount}")
    p.drawString(1*inch, height - 2.4*inch, f"Date: {payment.created_at.strftime('%d %b %Y, %H:%M')}")
    p.drawString(1*inch, height - 2.7*inch, f"Transaction ID: {payment.stripe_payment_intent_id}")
    p.drawString(1*inch, height - 3.2*inch, "Thank you for your payment!")
    p.showPage()
    p.save()

    # Save PDF to media/receipts/
    filename = f"receipt_{payment.id}.pdf"
    filepath = os.path.join(settings.MEDIA_ROOT, 'receipts', filename)
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, 'wb') as f:
        f.write(buffer.getvalue())
    return filepath

def send_payment_receipt(payment, pdf_path):
    """Email the PDF receipt to the client."""
    subject = "Your Payment Receipt"
    body = f"""
    Dear {payment.client_name},

    Thank you for your payment. Your transaction was successful.
    Please find attached the receipt.

    Regards,
    Job Consultancy
    """
    email = EmailMessage(
        subject,
        body,
        settings.DEFAULT_FROM_EMAIL,
        [payment.client_email],
    )
    email.attach_file(pdf_path)
    email.send()