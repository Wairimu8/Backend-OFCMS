from django.contrib import admin
from .models import FosterFamily, PlacementRequest, PlacementHistory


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
