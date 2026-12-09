"""DRF ViewSets and API views for team directory and authentication."""

from rest_framework import status, viewsets
from rest_framework.views import APIView
from rest_framework.response import Response

from .models import TeamMember
from .serializers import TeamMemberSerializer, LoginSerializer


class LoginView(APIView):
    """Authenticate a team member by email/password and issue an auth token."""

    authentication_classes = []
    permission_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        member = serializer.validated_data['member']
        token = member.generate_auth_token()
        return Response(
            {
                'token': token,
                'user': TeamMemberSerializer(member).data,
            },
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    """Clear the authenticated member's auth token."""

    def post(self, request):
        member = getattr(request, 'user', None)
        if member and isinstance(member, TeamMember):
            member.clear_auth_token()
        return Response({'message': 'Logged out successfully.'}, status=status.HTTP_200_OK)


class TeamMemberViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only REST API endpoint for listing and viewing team members."""

    serializer_class = TeamMemberSerializer
    queryset = TeamMember.objects.all()

    def get_queryset(self):
        from .services import filter_team_members_queryset
        return filter_team_members_queryset(TeamMember.objects.all(), self.request.query_params)
