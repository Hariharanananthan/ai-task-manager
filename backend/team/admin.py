"""Django admin configuration for team members."""

from django.contrib import admin

from .models import TeamMember


@admin.register(TeamMember)
class TeamMemberAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'role', 'department', 'availability', 'email')
    list_filter = ('department', 'availability')
    search_fields = ('full_name', 'role', 'email')
    ordering = ('full_name',)
