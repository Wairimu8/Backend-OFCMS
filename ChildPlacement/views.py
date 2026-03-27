from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.http import JsonResponse, FileResponse, Http404
from django.db.models import Q
import os

from .models import (
    Child, PlacementCase, HealthRecord, EducationDetail, 
    PlacementDocument, CaseHistory, ChildplacePermission
)


class PermissionMixin(LoginRequiredMixin):
    """Mixin to check custom permissions"""
    
    def get_permission(self, permission_type):
        """Get permission for current user"""
        try:
            perm = ChildplacePermission.objects.get(user=self.request.user)
            return getattr(perm, permission_type, False)
        except ChildplacePermission.DoesNotExist:
            # Admin users have all permissions
            return self.request.user.is_staff


class ChildListView(PermissionMixin, ListView):
    """List all children with filters"""
    model = Child
    template_name = 'childplacement/child_list.html'
    context_object_name = 'children'
    paginate_by = 20

    def get_queryset(self):
        queryset = Child.objects.all()
        
        # Filters
        status = self.request.GET.get('status')
        gender = self.request.GET.get('gender')
        search = self.request.GET.get('search')
        
        if status:
            queryset = queryset.filter(status=status)
        if gender:
            queryset = queryset.filter(gender=gender)
        if search:
            queryset = queryset.filter(
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search) |
                Q(registration_number__icontains=search)
            )
        
        return queryset.order_by('-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['can_edit'] = self.get_permission('can_edit_child_profiles')
        context['status_choices'] = Child.STATUS_CHOICES
        context['gender_choices'] = Child.GENDER_CHOICES
        return context


class ChildDetailView(PermissionMixin, DetailView):
    """Detailed view of a child with all their information"""
    model = Child
    template_name = 'childplacement/child_detail.html'
    context_object_name = 'child'
    pk_url_kwarg = 'pk'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        child = self.get_object()
        
        context['can_edit'] = self.get_permission('can_edit_child_profiles')
        context['can_upload_documents'] = self.get_permission('can_upload_documents')
        context['placement_case'] = child.placement_case if hasattr(child, 'placement_case') else None
        context['health_records'] = child.health_records.all()
        context['education_detail'] = child.education_detail if hasattr(child, 'education_detail') else None
        context['documents'] = child.placement_documents.all()
        context['case_history'] = CaseHistory.objects.filter(placement_case=context['placement_case']).order_by('-action_date') if context['placement_case'] else []
        
        return context


class ChildCreateView(PermissionMixin, CreateView):
    """Create a new child record"""
    model = Child
    template_name = 'childplacement/child_form.html'
    fields = [
        'first_name', 'last_name', 'date_of_birth', 'gender', 'registration_number',
        'phone_number', 'email', 'birth_certificate', 'national_id',
        'emergency_contact_name', 'emergency_contact_phone'
    ]
    success_url = reverse_lazy('childplacement:child_list')

    def test_func(self):
        """Check if user has permission to edit"""
        return self.get_permission('can_edit_child_profiles')

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        messages.success(self.request, 'Child record created successfully.')
        return super().form_valid(form)


class ChildUpdateView(PermissionMixin, UpdateView):
    """Update child information"""
    model = Child
    template_name = 'childplacement/child_form.html'
    fields = [
        'first_name', 'last_name', 'date_of_birth', 'gender', 'status',
        'phone_number', 'email', 'birth_certificate', 'national_id',
        'emergency_contact_name', 'emergency_contact_phone', 'placement_date'
    ]
    pk_url_kwarg = 'pk'

    def test_func(self):
        return self.get_permission('can_edit_child_profiles')

    def form_valid(self, form):
        messages.success(self.request, 'Child record updated successfully.')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('childplacement:child_detail', kwargs={'pk': self.object.pk})


class PlacementCaseDetailView(PermissionMixin, DetailView):
    """View placement case details"""
    model = PlacementCase
    template_name = 'childplacement/case_detail.html'
    context_object_name = 'case'
    pk_url_kwarg = 'pk'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['can_edit'] = self.get_permission('can_manage_cases')
        context['case_history'] = CaseHistory.objects.filter(placement_case=self.get_object()).order_by('-action_date')
        return context


class PlacementCaseCreateView(PermissionMixin, CreateView):
    """Create a new placement case"""
    model = PlacementCase
    template_name = 'childplacement/case_form.html'
    fields = [
        'child', 'case_number', 'reason_for_placement', 'background_information',
        'family_background', 'placement_type', 'placement_institution', 'assigned_caseworker'
    ]

    def test_func(self):
        return self.get_permission('can_manage_cases')

    def form_valid(self, form):
        messages.success(self.request, 'Placement case created successfully.')
        response = super().form_valid(form)
        # Log action in case history
        CaseHistory.objects.create(
            placement_case=form.instance,
            action='Case Created',
            description=f'Case {form.instance.case_number} created',
            action_by=self.request.user
        )
        return response

    def get_success_url(self):
        return reverse_lazy('childplacement:case_detail', kwargs={'pk': self.object.pk})


class PlacementCaseUpdateView(PermissionMixin, UpdateView):
    """Update placement case"""
    model = PlacementCase
    template_name = 'childplacement/case_form.html'
    fields = [
        'case_status', 'reason_for_placement', 'background_information',
        'family_background', 'placement_type', 'placement_institution',
        'assigned_caseworker', 'case_notes', 'case_closed_date'
    ]
    pk_url_kwarg = 'pk'

    def test_func(self):
        return self.get_permission('can_manage_cases')

    def form_valid(self, form):
        messages.success(self.request, 'Placement case updated successfully.')
        response = super().form_valid(form)
        # Log action in case history
        CaseHistory.objects.create(
            placement_case=form.instance,
            action='Case Updated',
            description='Case information updated',
            action_by=self.request.user
        )
        return response

    def get_success_url(self):
        return reverse_lazy('childplacement:case_detail', kwargs={'pk': self.object.pk})


class HealthRecordListView(PermissionMixin, ListView):
    """List health records for a child"""
    model = HealthRecord
    template_name = 'childplacement/health_record_list.html'
    context_object_name = 'records'
    paginate_by = 20

    def get_queryset(self):
        child_id = self.kwargs.get('child_id')
        return HealthRecord.objects.filter(child_id=child_id).order_by('-record_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['child'] = Child.objects.get(pk=self.kwargs['child_id'])
        context['can_edit'] = self.get_permission('can_edit_child_profiles')
        return context


class HealthRecordCreateView(PermissionMixin, CreateView):
    """Create health record for child"""
    model = HealthRecord
    template_name = 'childplacement/health_record_form.html'
    fields = [
        'height', 'weight', 'blood_type', 'medical_conditions', 'allergies',
        'medications', 'vaccination_status', 'last_checkup_date', 'mental_health_notes',
        'counseling_required', 'disabilities', 'special_needs', 'medical_provider', 'provider_contact'
    ]

    def test_func(self):
        return self.get_permission('can_edit_child_profiles')

    def form_valid(self, form):
        form.instance.child_id = self.kwargs['child_id']
        messages.success(self.request, 'Health record created successfully.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['child'] = Child.objects.get(pk=self.kwargs['child_id'])
        return context

    def get_success_url(self):
        return reverse_lazy('childplacement:health_record_list', kwargs={'child_id': self.kwargs['child_id']})


class EducationDetailUpdateView(PermissionMixin, UpdateView):
    """Create/Update education details for child"""
    model = EducationDetail
    template_name = 'childplacement/education_form.html'
    fields = [
        'school_name', 'school_type', 'current_level', 'current_grade', 'enrollment_status',
        'enrollment_date', 'academic_performance', 'exam_results', 'learning_difficulties',
        'support_needed', 'scholarships', 'school_contact', 'principal_name'
    ]

    def test_func(self):
        return self.get_permission('can_edit_child_profiles')

    def form_valid(self, form):
        messages.success(self.request, 'Education details updated successfully.')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('childplacement:child_detail', kwargs={'pk': self.object.child.pk})


class DocumentUploadView(PermissionMixin, CreateView):
    """Upload documents for a child"""
    model = PlacementDocument
    template_name = 'childplacement/document_upload.html'
    fields = [
        'document_type', 'document_title', 'description', 'document_file',
        'document_date', 'issued_by', 'expiry_date'
    ]

    def test_func(self):
        return self.get_permission('can_upload_documents')

    def form_valid(self, form):
        form.instance.child_id = self.kwargs['child_id']
        form.instance.uploaded_by = self.request.user
        form.instance.file_size = form.instance.document_file.size
        form.instance.file_type = form.instance.document_file.name.split('.')[-1]
        messages.success(self.request, 'Document uploaded successfully.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['child'] = Child.objects.get(pk=self.kwargs['child_id'])
        return context

    def get_success_url(self):
        return reverse_lazy('childplacement:child_detail', kwargs={'pk': self.kwargs['child_id']})


class DocumentListView(PermissionMixin, ListView):
    """List documents for a child"""
    model = PlacementDocument
    template_name = 'childplacement/document_list.html'
    context_object_name = 'documents'
    paginate_by = 20

    def get_queryset(self):
        child_id = self.kwargs.get('child_id')
        return PlacementDocument.objects.filter(child_id=child_id).order_by('-document_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['child'] = Child.objects.get(pk=self.kwargs['child_id'])
        context['can_upload'] = self.get_permission('can_upload_documents')
        return context


@login_required
def download_document(request, doc_id):
    """Download a document"""
    document = get_object_or_404(PlacementDocument, pk=doc_id)
    
    if not document.document_file:
        raise Http404("Document not found")
    
    file_path = document.document_file.path
    if os.path.exists(file_path):
        response = FileResponse(open(file_path, 'rb'))
        response['Content-Disposition'] = f'attachment; filename="{document.document_title}"'
        return response
    else:
        raise Http404("File not found")


@login_required
def dashboard(request):
    """Dashboard view with overview statistics"""
    context = {
        'total_children': Child.objects.exclude(status__in=['Placed', 'Adopted', 'Transferred']).count(),
        'active_children': Child.objects.filter(status='Active').count(),
        'placed_children': Child.objects.filter(status='Placed').count(),
        'open_cases': PlacementCase.objects.filter(case_status='Open').count(),
        'recent_children': Child.objects.all()[:5],
        'recent_documents': PlacementDocument.objects.all()[:10],
    }
    return render(request, 'childplacement/dashboard.html', context)
