"""Query and filtering helpers for the team app."""

from django.db.models import Q

from .models import TeamMember


def filter_team_members_queryset(queryset, params):
    """Filter team members by department, availability, or search keyword."""
    department = (params.get('department') or '').strip()
    if department and department in TeamMember.Department.values:
        queryset = queryset.filter(department=department)

    availability = (params.get('availability') or '').strip()
    if availability and availability in TeamMember.Availability.values:
        queryset = queryset.filter(availability=availability)

    search = (params.get('search') or '').strip()
    if search:
        queryset = queryset.filter(
            Q(full_name__icontains=search)
            | Q(role__icontains=search)
            | Q(email__icontains=search)
            | Q(location__icontains=search)
        )

    return queryset.order_by('full_name', 'id')
