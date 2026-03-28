from django.core.management.base import BaseCommand
from ChildPlacement.models import Child
from placements.models import PlacementHistory, AdoptionHistory, PlacementRequest


class Command(BaseCommand):
    help = 'Fix children whose status is inconsistent with their placement records'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true', help='Show what would change without saving')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        fixed_placed = 0
        fixed_adopted = 0
        fixed_pending = 0

        # Children with active placement history but not marked as Placed
        children_with_active_placement = Child.objects.exclude(
            status='Placed'
        ).filter(
            placement_history__end_date__isnull=True
        ).distinct()

        for child in children_with_active_placement:
            placement = PlacementHistory.objects.filter(
                child=child, end_date__isnull=True
            ).select_related('family').first()
            if not placement:
                continue
            self.stdout.write(
                f"  {child.first_name} {child.last_name} "
                f"(status={child.status}) has active placement with {placement.family.family_name}"
            )
            if not dry_run:
                child.status = 'Placed'
                child.placement_date = placement.placement_date
                child.save(update_fields=['status', 'placement_date'])
            fixed_placed += 1

        # Children with adoption history but not marked as Adopted
        adopted_child_ids = AdoptionHistory.objects.values_list('child_id', flat=True)
        children_adopted_not_marked = Child.objects.filter(
            id__in=adopted_child_ids
        ).exclude(status='Adopted')

        for child in children_adopted_not_marked:
            adoption = child.adoption_history
            self.stdout.write(
                f"  {child.first_name} {child.last_name} "
                f"(status={child.status}) has adoption record with {adoption.family.family_name}"
            )
            if not dry_run:
                child.status = 'Adopted'
                child.placement_date = adoption.finalization_date
                child.save(update_fields=['status', 'placement_date'])
            fixed_adopted += 1

        # Children with pending/submitted placement requests but not marked as Pending Placement
        children_with_pending_requests = Child.objects.filter(
            placement_requests__status__in=['Pending', 'Submitted to DCS']
        ).exclude(
            status__in=['Pending Placement', 'Placed', 'Adopted']
        ).distinct()

        for child in children_with_pending_requests:
            pending_req = PlacementRequest.objects.filter(
                child=child, status__in=['Pending', 'Submitted to DCS']
            ).select_related('family').first()
            if not pending_req:
                continue
            self.stdout.write(
                f"  {child.first_name} {child.last_name} "
                f"(status={child.status}) has pending request with {pending_req.family.family_name}"
            )
            if not dry_run:
                child.status = 'Pending Placement'
                child.save(update_fields=['status'])
            fixed_pending += 1

        prefix = '[DRY RUN] Would fix' if dry_run else 'Fixed'
        self.stdout.write(self.style.SUCCESS(
            f"{prefix} {fixed_placed} to 'Placed', {fixed_adopted} to 'Adopted', "
            f"{fixed_pending} to 'Pending Placement'"
        ))
        if not fixed_placed and not fixed_adopted and not fixed_pending:
            self.stdout.write(self.style.SUCCESS("All child statuses are consistent."))
