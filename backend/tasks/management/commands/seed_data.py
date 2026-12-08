"""Idempotent management command to seed sample tasks and team members."""

from django.core.management.base import BaseCommand

from tasks.models import Task
from tasks.seed_data import seed_sample_tasks
from team.models import TeamMember
from team.seed_data import seed_sample_members


class Command(BaseCommand):
    help = 'Seed initial sample tasks (12) and team members (5) without creating duplicates.'

    def handle(self, *args, **options):
        created_tasks = seed_sample_tasks(Task)
        created_members = seed_sample_members(TeamMember)
        self.stdout.write(
            self.style.SUCCESS(
                f'Seed check complete: {created_tasks} tasks created, '
                f'{created_members} team members created '
                f'(totals: {Task.objects.count()} tasks, {TeamMember.objects.count()} members).'
            )
        )
