"""API and model tests for the team app."""

from django.core.management import call_command
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from tasks.models import Task

from .models import TeamMember


class TeamMemberAPITestCase(APITestCase):
    """Verify team seeding, read-only directory API, and independence from tasks."""

    def test_seeded_members_exist_and_no_duplicates(self):
        self.assertEqual(TeamMember.objects.count(), 5)
        call_command('seed_data')
        self.assertEqual(TeamMember.objects.count(), 5)

    def test_team_member_tracks_assigned_tasks_relation(self):
        member = TeamMember.objects.first()
        task = Task.objects.first()
        task.assignee = member
        task.save()
        self.assertEqual(member.tasks.count(), 1)
        self.assertEqual(member.tasks.first().id, task.id)

    def test_list_filter_and_retrieve_team_members(self):
        list_url = reverse('team-member-list')
        res = self.client.get(list_url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 5)

        filtered_res = self.client.get(list_url, {'department': 'engineering'})
        self.assertEqual(filtered_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(filtered_res.data), 1)
        self.assertEqual(filtered_res.data[0]['full_name'], 'Elena Rostova')

        detail_url = reverse('team-member-detail', args=[filtered_res.data[0]['id']])
        detail_res = self.client.get(detail_url)
        self.assertEqual(detail_res.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_res.data['email'], 'elena.rostova@taskflow.io')
