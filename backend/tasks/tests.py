"""API and model tests for the tasks app."""

from datetime import date, timedelta

from django.core.management import call_command
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from team.models import TeamMember

from .models import Task


class TaskAPITestCase(APITestCase):
    """Verify task seeding, CRUD endpoints, validation, filtering, and statistics."""

    def test_seeded_tasks_exist_and_seed_command_is_idempotent(self):
        self.assertEqual(Task.objects.count(), 12)
        statuses = set(Task.objects.values_list('status', flat=True))
        priorities = set(Task.objects.values_list('priority', flat=True))
        self.assertEqual(statuses, {'todo', 'in_progress', 'in_review', 'done'})
        self.assertEqual(priorities, {'low', 'medium', 'high', 'urgent'})

        call_command('seed_data')
        self.assertEqual(Task.objects.count(), 12)

    def test_assign_reassign_and_unassign_task(self):
        member_one = TeamMember.objects.order_by('id').first()
        member_two = TeamMember.objects.order_by('id').last()
        list_url = reverse('task-list')

        create_res = self.client.post(
            list_url,
            {
                'title': 'Configure assignee persistence',
                'status': 'todo',
                'priority': 'high',
                'assignee': member_one.id,
            },
            format='json',
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(create_res.data['assignee'], member_one.id)
        self.assertEqual(create_res.data['assignee_detail']['full_name'], member_one.full_name)

        detail_url = reverse('task-detail', args=[create_res.data['id']])

        reassign_res = self.client.patch(detail_url, {'assignee': member_two.id}, format='json')
        self.assertEqual(reassign_res.status_code, status.HTTP_200_OK)
        self.assertEqual(reassign_res.data['assignee'], member_two.id)
        self.assertEqual(reassign_res.data['assignee_detail']['id'], member_two.id)

        unassign_res = self.client.patch(detail_url, {'assignee': None}, format='json')
        self.assertEqual(unassign_res.status_code, status.HTTP_200_OK)
        self.assertIsNone(unassign_res.data['assignee'])
        self.assertIsNone(unassign_res.data['assignee_detail'])

    def test_invalid_assignee_returns_validation_error(self):
        list_url = reverse('task-list')
        res_missing = self.client.post(
            list_url,
            {
                'title': 'Task with invalid assignee',
                'assignee': 99999,
            },
            format='json',
        )
        self.assertEqual(res_missing.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('assignee', res_missing.data['errors'])

        existing_task = Task.objects.first()
        detail_url = reverse('task-detail', args=[existing_task.id])
        res_bad_type = self.client.patch(detail_url, {'assignee': 'not-an-id'}, format='json')
        self.assertEqual(res_bad_type.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('assignee', res_bad_type.data['errors'])

    def test_filter_by_assignee_and_unassigned(self):
        member = TeamMember.objects.first()
        task = Task.objects.first()
        task.assignee = member
        task.save()

        list_url = reverse('task-list')
        assigned_res = self.client.get(list_url, {'assignee': member.id})
        self.assertEqual(assigned_res.status_code, status.HTTP_200_OK)
        self.assertEqual([item['id'] for item in assigned_res.data], [task.id])

        unassigned_res = self.client.get(list_url, {'assignee': 'unassigned'})
        self.assertEqual(unassigned_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(unassigned_res.data), 11)

        invalid_filter_res = self.client.get(list_url, {'assignee': 'invalid'})
        self.assertEqual(invalid_filter_res.status_code, status.HTTP_200_OK)
        self.assertEqual(invalid_filter_res.data, [])

    def test_deleting_team_member_preserves_task_as_unassigned(self):
        temp_member = TeamMember.objects.create(
            full_name='Temp Contractor',
            email='temp.contractor@taskflow.io',
            role='Backend Engineer',
        )
        task = Task.objects.create(title='Temporary integration task', assignee=temp_member)
        temp_member.delete()
        task.refresh_from_db()
        self.assertIsNone(task.assignee)

    def test_create_retrieve_update_delete_task(self):
        list_url = reverse('task-list')
        payload = {
            'title': 'Implement export to CSV endpoint',
            'description': 'Allow downloading filtered task lists as CSV.',
            'status': 'todo',
            'priority': 'high',
            'due_date': (date.today() + timedelta(days=3)).isoformat(),
            'estimated_hours': '4.5',
            'tags': 'backend, export, backend',
        }
        create_res = self.client.post(list_url, payload, format='json')
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        task_id = create_res.data['id']
        self.assertEqual(create_res.data['tags'], 'backend, export')
        self.assertEqual(create_res.data['tag_list'], ['backend', 'export'])

        detail_url = reverse('task-detail', args=[task_id])
        get_res = self.client.get(detail_url)
        self.assertEqual(get_res.status_code, status.HTTP_200_OK)
        self.assertEqual(get_res.data['title'], 'Implement export to CSV endpoint')

        patch_res = self.client.patch(detail_url, {'status': 'in_progress'}, format='json')
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data['status'], 'in_progress')

        delete_res = self.client.delete(detail_url)
        self.assertEqual(delete_res.status_code, status.HTTP_204_NO_CONTENT)

        missing_res = self.client.get(detail_url)
        self.assertEqual(missing_res.status_code, status.HTTP_404_NOT_FOUND)

    def test_validation_rejects_invalid_inputs(self):
        list_url = reverse('task-list')
        bad_payload = {
            'title': 'Hi',
            'status': 'invalid_status',
            'priority': 'urgent',
            'estimated_hours': '-2.0',
        }
        res = self.client.post(list_url, bad_payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('errors', res.data)
        self.assertIn('title', res.data['errors'])
        self.assertIn('status', res.data['errors'])
        self.assertIn('estimated_hours', res.data['errors'])

    def test_filtering_and_statistics_endpoint(self):
        list_url = reverse('task-list')
        res = self.client.get(list_url, {'status': 'done'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(all(item['status'] == 'done' for item in res.data))

        stats_url = reverse('task-stats')
        stats_res = self.client.get(stats_url)
        self.assertEqual(stats_res.status_code, status.HTTP_200_OK)
        self.assertEqual(stats_res.data['total'], 12)
        self.assertEqual(sum(stats_res.data['by_status'].values()), 12)
        self.assertEqual(sum(stats_res.data['by_priority'].values()), 12)
        self.assertEqual(len(stats_res.data['recent_tasks']), 5)
