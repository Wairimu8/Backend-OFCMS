from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from ChildPlacement.models import Child
from placements.models import PlacementHistory
from followups.models import FollowUpVisit

@login_required
def reports_overview(request):
    context = {
        'total_children': Child.objects.exclude(status__in=['Placed', 'Adopted', 'Transferred']).count(),
        'placements': PlacementHistory.objects.count(),
        'overdue_visits': FollowUpVisit.objects.filter(status='Scheduled').count(),
    }
    return render(request, 'reporting/overview.html', context)
