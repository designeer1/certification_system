from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.http import JsonResponse, HttpResponse
from django.contrib import messages
from django.db.models import Q
from .models import Student
from .forms import StudentForm, ImportForm
from .resources import StudentResource
from tablib import Dataset

class StudentListView(ListView):
    model = Student
    template_name = 'students/student_list.html'
    context_object_name = 'students'
    paginate_by = 10
    
    def get_queryset(self):
        queryset = super().get_queryset()
        search_query = self.request.GET.get('search', '')
        if search_query:
            queryset = queryset.filter(
                Q(full_name__icontains=search_query) |
                Q(email__icontains=search_query) |
                Q(certificate_id__icontains=search_query)
            )
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_query'] = self.request.GET.get('search', '')
        return context

class StudentCreateView(CreateView):
    model = Student
    form_class = StudentForm
    template_name = 'students/student_form.html'
    success_url = reverse_lazy('student_list')
    
    def form_valid(self, form):
        messages.success(self.request, 'Student created successfully!')
        return super().form_valid(form)

class StudentUpdateView(UpdateView):
    model = Student
    form_class = StudentForm
    template_name = 'students/student_form.html'
    success_url = reverse_lazy('student_list')
    
    def form_valid(self, form):
        messages.success(self.request, 'Student updated successfully!')
        return super().form_valid(form)

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

class StudentDeleteView(DeleteView):
    model = Student
    success_url = reverse_lazy('student_list')
    
    def delete(self, request, *args, **kwargs):
        self.object = self.get_object()
        self.object.delete()
        return JsonResponse({'status': 'success'})

# Add this decorator for the bulk delete functionality
@csrf_exempt
def bulk_delete_students(request):
    if request.method == 'POST':
        try:
            student_ids = json.loads(request.body).get('student_ids', [])
            deleted_count = 0
            
            for student_id in student_ids:
                try:
                    student = Student.objects.get(id=student_id)
                    student.delete()
                    deleted_count += 1
                except Student.DoesNotExist:
                    continue
            
            return JsonResponse({
                'status': 'success',
                'message': f'Successfully deleted {deleted_count} students'
            })
            
        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            }, status=500)
    
    return JsonResponse({
        'status': 'error',
        'message': 'Invalid request method'
    }, status=400)

def import_students(request):
    if request.method == 'POST':
        form = ImportForm(request.POST, request.FILES)
        if form.is_valid():
            organization = form.cleaned_data['organization']
            
            try:
                csv_file = request.FILES['file']
                decoded_file = csv_file.read().decode('utf-8').splitlines()
                reader = csv.reader(decoded_file)
                
                # Skip header row
                next(reader, None)
                
                for row in reader:
                    if len(row) >= 7:  # Ensure we have enough columns
                        student = Student(
                            full_name=row[0],
                            email=row[1],
                            mobile=row[2] if len(row) > 2 and row[2] else None,
                            specialization=row[3],
                            organization=organization,
                            institution=row[5] if len(row) > 5 else "Quality Thought Institution",
                            start_date=row[6],
                            end_date=row[7] if len(row) > 7 else row[6]  # Use start date if end date not provided
                        )
                        student.save()
                
                messages.success(request, 'Students imported successfully!')
                return redirect('student_list')
            except Exception as e:
                messages.error(request, f'Error importing students: {str(e)}')
    else:
        form = ImportForm()
    
    return render(request, 'students/import.html', {'form': form})


def export_students(request):
    # Create the HttpResponse object with the appropriate CSV header.
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="students.csv"'
    
    # Create a CSV writer
    writer = csv.writer(response)
    
    # Write the header row
    writer.writerow(['Full Name', 'Email', 'Mobile', 'Specialization', 'Organization', 'Institution', 'Start Date', 'End Date'])
    
    # Write data rows
    students = Student.objects.all()
    for student in students:
        writer.writerow([
            student.full_name,
            student.email,
            student.mobile or '',
            student.specialization,
            student.organization,
            student.institution,
            student.start_date,
            student.end_date
        ])
    
    return response


from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
from .utils import generate_certificate, send_certificate_email

@csrf_exempt
def send_certificate(request, student_id):
    if request.method == 'POST':
        try:
            student = Student.objects.get(id=student_id)
            
            # Generate certificate
            certificate_path = generate_certificate(student)
            
            # Send email
            success = send_certificate_email(student, certificate_path)
            
            if success:
                return JsonResponse({
                    'status': 'success',
                    'message': 'Certificate sent successfully',
                    'student_name': student.full_name
                })
            else:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Failed to send certificate'
                }, status=500)
                
        except Student.DoesNotExist:
            return JsonResponse({
                'status': 'error',
                'message': 'Student not found'
            }, status=404)
        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            }, status=500)
        


@csrf_exempt
def send_certificate(request, student_id):
    if request.method == 'POST':
        try:
            student = Student.objects.get(id=student_id)
            
            # For testing purposes - simulate certificate generation
            if settings.DEBUG:
                # Simulate success for testing
                return JsonResponse({
                    'status': 'success',
                    'message': 'Certificate sent successfully (simulated)',
                    'student_name': student.full_name
                })
            
            # Generate certificate
            certificate_path = generate_certificate(student)
            
            if certificate_path:
                # Send email
                success = send_certificate_email(student, certificate_path)
                
                if success:
                    return JsonResponse({
                        'status': 'success',
                        'message': 'Certificate sent successfully',
                        'student_name': student.full_name
                    })
                else:
                    return JsonResponse({
                        'status': 'error',
                        'message': 'Failed to send certificate'
                    }, status=500)
            else:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Failed to generate certificate'
                }, status=500)
                
        except Student.DoesNotExist:
            return JsonResponse({
                'status': 'error',
                'message': 'Student not found'
            }, status=404)
        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            }, status=500)