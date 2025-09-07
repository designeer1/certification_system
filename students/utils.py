from io import BytesIO
from django.template.loader import render_to_string
from django.core.mail import EmailMessage
from django.conf import settings
from reports.models import EmailReport
from xhtml2pdf import pisa
import os
import threading

class EmailThread(threading.Thread):
    def __init__(self, email, student):
        self.email = email
        self.student = student
        threading.Thread.__init__(self)
    
    def run(self):
        try:
            self.email.send()
            # Log success
            EmailReport.objects.create(
                student=self.student,
                status='success'
            )
            return True
        except Exception as e:
            # Log failure
            EmailReport.objects.create(
                student=self.student,
                status='failed',
                error_message=str(e)
            )
            return False

def generate_certificate(student):
    # Render certificate template with student data
    html_string = render_to_string('certificate_template.html', {
        'student': student,
        'template': student.template
    })
    
    # Generate PDF using xhtml2pdf
    result = BytesIO()
    pdf = pisa.pisaDocument(BytesIO(html_string.encode("UTF-8")), result)
    
    if not pdf.err:
        # Save certificate
        filename = f"certificate_{student.certificate_id}.pdf"
        file_path = os.path.join(settings.MEDIA_ROOT, 'certificates', filename)
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        with open(file_path, 'wb') as f:
            f.write(result.getvalue())
        
        return file_path
    
    return None

def send_certificate_email(student, certificate_path):
    if not certificate_path:
        return False
        
    subject = f"Your Certificate - {student.specialization}"
    message = f"""
Dear {student.full_name},

Please find attached your certificate for {student.specialization}.

Best regards,
Quality Thought Institution
"""
    email = EmailMessage(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [student.email]
    )
    
    try:
        with open(certificate_path, 'rb') as f:
            email.attach(f'certificate_{student.certificate_id}.pdf', f.read(), 'application/pdf')
        
        # Send email in background thread
        email_thread = EmailThread(email, student)
        email_thread.start()
        return True
    except Exception as e:
        # Log failure
        EmailReport.objects.create(
            student=student,
            status='failed',
            error_message=str(e)
        )
        return False