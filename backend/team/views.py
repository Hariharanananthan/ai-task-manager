"""DRF ViewSets for viewing the team directory."""

from rest_framework import viewsets

from .models import TeamMember
from .serializers import TeamMemberSerializer
from .services import filter_team_members_queryset


class TeamMemberViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only REST API endpoint for listing and viewing team members."""

    serializer_class = TeamMemberSerializer
    queryset = TeamMember.objects.all()

    def get_queryset(self):
        return filter_team_members_queryset(TeamMember.objects.all(), self.request.query_params)
