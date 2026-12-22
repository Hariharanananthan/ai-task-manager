"""Token-based authentication for TeamMember auth_token."""

from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from team.models import TeamMember


class TokenAuthentication(BaseAuthentication):
    """Authenticate requests using the TeamMember.auth_token field.

    Expected header: Authorization: Token <token>
    """

    keyword = 'Token'

    def authenticate_header(self, request):
        return self.keyword

    def authenticate(self, request):
        auth = request.headers.get('Authorization', '')
        if not auth:
            return None
        parts = auth.split()
        if len(parts) != 2 or parts[0] != self.keyword:
            return None
        token = parts[1]
        try:
            member = TeamMember.objects.get(auth_token=token)
        except TeamMember.DoesNotExist:
            raise AuthenticationFailed('Invalid or expired token.')
        if not member.auth_token:
            raise AuthenticationFailed('Token is no longer valid.')
        return (member, None)
