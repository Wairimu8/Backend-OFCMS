from django.contrib import admin
from .models import (
    FosterFamily, PlacementRequest, PlacementHistory, PlacementDocument,
    AdoptionApplication, AdoptionDocument, AdoptionHistory
)


@admin.register(FosterFamily)
class FosterFamilyAdmin(admin.ModelAdmin):
    list_display = ('family_name', 'approved', 'primary_contact')
    list_filter = ('approved',)
    search_fields = ('family_name',)


@admin.register(PlacementRequest)
class PlacementRequestAdmin(admin.ModelAdmin):
    list_display = ('child', 'family', 'status', 'requested_by', 'requested_date')
    list_filter = ('status', 'requested_date')
    search_fields = ('child__first_name', 'family__family_name')


@admin.register(PlacementHistory)
class PlacementHistoryAdmin(admin.ModelAdmin):
    list_display = ('child', 'family', 'placement_date', 'end_date')
    list_filter = ('placement_date',)
    search_fields = ('child__first_name', 'family__family_name')


@admin.register(PlacementDocument)
class PlacementDocumentAdmin(admin.ModelAdmin):
    list_display = ('document_type', 'placement_request', 'file_name', 'uploaded_date')
    list_filter = ('document_type', 'uploaded_date')
    search_fields = ('file_name', 'placement_request__child__first_name')


@admin.register(AdoptionApplication)
class AdoptionApplicationAdmin(admin.ModelAdmin):
    list_display = ('child', 'family', 'status', 'submitted_date', 'finalization_date')
    list_filter = ('status', 'submitted_date')
    search_fields = ('child__first_name', 'family__family_name')
    readonly_fields = ('created_at', 'updated_at', 'application_date')


@admin.register(AdoptionDocument)
class AdoptionDocumentAdmin(admin.ModelAdmin):
    list_display = ('document_type', 'adoption_application', 'file_name', 'uploaded_date')
    list_filter = ('document_type', 'uploaded_date')
    search_fields = ('file_name', 'adoption_application__child__first_name')


@admin.register(AdoptionHistory)
class AdoptionHistoryAdmin(admin.ModelAdmin):
    list_display = ('child', 'family', 'finalization_date', 'court_order_number')
    list_filter = ('finalization_date',)
    search_fields = ('child__first_name', 'family__family_name', 'court_order_number')
    readonly_fields = ('created_at',)
