from django.contrib import admin
from .models import (
    Child, PlacementCase, HealthRecord, EducationDetail, 
    PlacementDocument, CaseHistory, ChildplacePermission
)


@admin.register(Child)
class ChildAdmin(admin.ModelAdmin):
    list_display = ('registration_number', 'first_name', 'last_name', 'date_of_birth', 'status', 'admission_date')
    list_filter = ('status', 'gender', 'admission_date', 'placement_date')
    search_fields = ('registration_number', 'first_name', 'last_name', 'email')
    readonly_fields = ('created_at', 'updated_at', 'admission_date')
    fieldsets = (
        ('Personal Information', {
            'fields': ('first_name', 'last_name', 'date_of_birth', 'gender', 'registration_number')
        }),
        ('Contact Information', {
            'fields': ('phone_number', 'email')
        }),
        ('Identification', {
            'fields': ('birth_certificate', 'national_id')
        }),
        ('Emergency Contact', {
            'fields': ('emergency_contact_name', 'emergency_contact_phone')
        }),
        ('Placement Information', {
            'fields': ('status', 'admission_date', 'placement_date', 'created_by')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


@admin.register(PlacementCase)
class PlacementCaseAdmin(admin.ModelAdmin):
    list_display = ('case_number', 'child', 'case_status', 'assigned_caseworker', 'case_opened_date')
    list_filter = ('case_status', 'case_opened_date', 'placement_type')
    search_fields = ('case_number', 'child__first_name', 'child__last_name')
    readonly_fields = ('created_at', 'updated_at', 'case_opened_date')
    fieldsets = (
        ('Case Information', {
            'fields': ('child', 'case_number', 'case_status')
        }),
        ('Case Details', {
            'fields': ('reason_for_placement', 'background_information', 'family_background')
        }),
        ('Placement Details', {
            'fields': ('placement_type', 'placement_institution')
        }),
        ('Case Management', {
            'fields': ('assigned_caseworker', 'case_notes')
        }),
        ('Dates', {
            'fields': ('case_opened_date', 'case_closed_date')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


@admin.register(HealthRecord)
class HealthRecordAdmin(admin.ModelAdmin):
    list_display = ('child', 'height', 'weight', 'blood_type', 'record_date', 'counseling_required')
    list_filter = ('counseling_required', 'record_date', 'blood_type')
    search_fields = ('child__first_name', 'child__last_name')
    readonly_fields = ('created_at', 'updated_at', 'record_date')
    fieldsets = (
        ('Child', {
            'fields': ('child',)
        }),
        ('Physical Health', {
            'fields': ('height', 'weight', 'blood_type')
        }),
        ('Medical Information', {
            'fields': ('medical_conditions', 'allergies', 'medications', 'vaccination_status', 'last_checkup_date')
        }),
        ('Mental Health & Special Needs', {
            'fields': ('mental_health_notes', 'counseling_required', 'disabilities', 'special_needs')
        }),
        ('Medical Provider', {
            'fields': ('medical_provider', 'provider_contact')
        }),
        ('Timestamps', {
            'fields': ('record_date', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


@admin.register(EducationDetail)
class EducationDetailAdmin(admin.ModelAdmin):
    list_display = ('child', 'school_name', 'current_level', 'current_grade', 'enrollment_status')
    list_filter = ('current_level', 'enrollment_status', 'enrollment_date')
    search_fields = ('child__first_name', 'child__last_name', 'school_name')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Child', {
            'fields': ('child',)
        }),
        ('School Information', {
            'fields': ('school_name', 'school_type', 'current_level', 'current_grade')
        }),
        ('Enrollment', {
            'fields': ('enrollment_status', 'enrollment_date')
        }),
        ('Academic Performance', {
            'fields': ('academic_performance', 'exam_results', 'learning_difficulties')
        }),
        ('Support', {
            'fields': ('support_needed', 'scholarships')
        }),
        ('School Contact', {
            'fields': ('school_contact', 'principal_name')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


@admin.register(PlacementDocument)
class PlacementDocumentAdmin(admin.ModelAdmin):
    list_display = ('document_type', 'child', 'document_title', 'document_date', 'is_verified', 'uploaded_by')
    list_filter = ('document_type', 'is_verified', 'document_date', 'upload_date')
    search_fields = ('document_title', 'child__first_name', 'child__last_name')
    readonly_fields = ('upload_date', 'file_size')
    fieldsets = (
        ('Document Information', {
            'fields': ('child', 'document_type', 'document_title', 'description')
        }),
        ('File Details', {
            'fields': ('document_file', 'file_size', 'file_type')
        }),
        ('Document Meta', {
            'fields': ('document_date', 'issued_by', 'expiry_date')
        }),
        ('Verification', {
            'fields': ('is_verified', 'verified_by', 'verified_date')
        }),
        ('Upload Information', {
            'fields': ('uploaded_by', 'upload_date')
        })
    )


@admin.register(CaseHistory)
class CaseHistoryAdmin(admin.ModelAdmin):
    list_display = ('placement_case', 'action', 'action_by', 'action_date')
    list_filter = ('action_date', 'action')
    search_fields = ('placement_case__case_number', 'action')
    readonly_fields = ('action_date',)


@admin.register(ChildplacePermission)
class ChildplacePermissionAdmin(admin.ModelAdmin):
    list_display = ('user', 'can_view_child_profiles', 'can_edit_child_profiles', 'can_upload_documents', 'can_manage_cases')
    list_filter = ('can_view_child_profiles', 'can_edit_child_profiles', 'can_upload_documents', 'can_manage_cases')
    search_fields = ('user__username', 'user__first_name', 'user__last_name')
    readonly_fields = ('created_at', 'updated_at')
