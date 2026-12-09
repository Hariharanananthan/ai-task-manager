"""URL routing for the team app."""

from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import TeamMemberViewSet, LoginView, LogoutView

router = DefaultRouter()
router.register('', TeamMemberViewSet, basename='team-member')

urlpatterns = [
    path('login/', LoginView.as_view(), name='team-login'),
    path('logout/', LogoutView.as_view(), name='team-logout'),
] + router.urls
