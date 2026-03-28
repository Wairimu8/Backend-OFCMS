from rest_framework import serializers
from .models import Child, PlacementCase, HealthRecord, EducationDetail, PlacementDocument, CaseHistory


class ChildSerializer(serializers.ModelSerializer):
    placement_details = serializers.SerializerMethodField()

    class Meta:
        model = Child
        fields = '__all__'

    def _get_effective_status(self, obj):
        """Derive status from placement records if the stored status is inconsistent."""
        stored = obj.status
        if stored in ('Pending Placement', 'Placed', 'Adopted'):
            return stored
        # Check for adoption history → should be Adopted
        try:
            if obj.adoption_history:
                return 'Adopted'
        except Child.adoption_history.RelatedObjectDoesNotExist:
            pass
        # Check for active placement history → should be Placed
        if obj.placement_history.filter(end_date__isnull=True).exists():
            return 'Placed'
        # Check for pending/submitted placement requests → Pending Placement
        from placements.models import PlacementRequest
        if PlacementRequest.objects.filter(
            child=obj, status__in=['Pending', 'Submitted to DCS']
        ).exists():
            return 'Pending Placement'
        return stored

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['status'] = self._get_effective_status(instance)
        return data

    def get_placement_details(self, obj):
        """Return placement/adoption details for placed, pending, or adopted children."""
        effective_status = self._get_effective_status(obj)
        if effective_status == 'Placed':
            placement = obj.placement_history.filter(end_date__isnull=True).select_related('family').first()
            if placement:
                return {
                    'family_name': placement.family.family_name,
                    'placement_status': 'Active Foster Placement',
                    'placement_date': placement.placement_date,
                }
        elif effective_status == 'Adopted':
            try:
                adoption = obj.adoption_history
                return {
                    'family_name': adoption.family.family_name if adoption.family else None,
                    'placement_status': 'Adopted',
                    'placement_date': adoption.finalization_date,
                }
            except Exception:
                pass
        elif effective_status == 'Pending Placement':
            from placements.models import PlacementRequest
            pending = PlacementRequest.objects.filter(
                child=obj, status__in=['Pending', 'Submitted to DCS']
            ).select_related('family').first()
            if pending:
                return {
                    'family_name': pending.family.family_name,
                    'placement_status': 'Pending Approval',
                    'placement_date': None,
                }
        return None


class HealthRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = HealthRecord
        fields = '__all__'


class EducationDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = EducationDetail
        fields = '__all__'


class PlacementDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlacementDocument
        fields = '__all__'


class CaseHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = CaseHistory
        fields = '__all__'


class PlacementCaseSerializer(serializers.ModelSerializer):
    history = CaseHistorySerializer(many=True, read_only=True)

    class Meta:
        model = PlacementCase
        fields = '__all__'
