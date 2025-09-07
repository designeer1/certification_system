from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.contrib import messages
from django.http import JsonResponse
from .models import CertificateTemplate
from .forms import CertificateTemplateForm

class TemplateListView(ListView):
    model = CertificateTemplate
    template_name = 'templates_app/template_list.html'
    context_object_name = 'templates'
    paginate_by = 10

class TemplateCreateView(CreateView):
    model = CertificateTemplate
    form_class = CertificateTemplateForm
    template_name = 'templates_app/template_form.html'
    success_url = reverse_lazy('template_list')
    
    def form_valid(self, form):
        messages.success(self.request, 'Template created successfully!')
        return super().form_valid(form)

class TemplateUpdateView(UpdateView):
    model = CertificateTemplate
    form_class = CertificateTemplateForm
    template_name = 'templates_app/template_form.html'
    success_url = reverse_lazy('template_list')
    
    def form_valid(self, form):
        messages.success(self.request, 'Template updated successfully!')
        return super().form_valid(form)

class TemplateDeleteView(DeleteView):
    model = CertificateTemplate
    success_url = reverse_lazy('template_list')
    
    def delete(self, request, *args, **kwargs):
        self.object = self.get_object()
        self.object.delete()
        return JsonResponse({'status': 'success'})