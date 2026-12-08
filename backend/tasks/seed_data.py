"""Idempotent sample task definitions and seeding helper."""

from datetime import date, timedelta


def get_sample_tasks():
    """Return 12 realistic sample tasks spanning all statuses and priorities."""
    today = date.today()
    return [
        {
            'title': 'Configure CI/CD pipeline for staging deployments',
            'description': (
                'Set up automated test execution, linting, and artifact builds on pull '
                'requests targeting the staging branch with Slack release notifications.'
            ),
            'status': 'done',
            'priority': 'high',
            'due_date': today - timedelta(days=5),
            'estimated_hours': '6.0',
            'tags': 'devops, ci-cd, automation',
        },
        {
            'title': 'Audit API rate limiting and throttling rules',
            'description': (
                'Review burst and sustained rate limits across public REST endpoints and '
                'ensure 429 responses include Retry-After headers.'
            ),
            'status': 'in_review',
            'priority': 'urgent',
            'due_date': today - timedelta(days=1),
            'estimated_hours': '4.5',
            'tags': 'backend, security, api',
        },
        {
            'title': 'Design responsive dashboard analytics layout',
            'description': (
                'Finalize spacing, card hierarchy, and mobile breakpoints for the main '
                'metrics overview and status distribution widgets.'
            ),
            'status': 'done',
            'priority': 'medium',
            'due_date': today - timedelta(days=3),
            'estimated_hours': '8.0',
            'tags': 'frontend, ui, dashboard',
        },
        {
            'title': 'Implement database query indexing for task search',
            'description': (
                'Profile search queries on large task datasets and verify index coverage '
                'on status, priority, and due date filter combinations.'
            ),
            'status': 'in_progress',
            'priority': 'high',
            'due_date': today + timedelta(days=2),
            'estimated_hours': '5.0',
            'tags': 'database, performance',
        },
        {
            'title': 'Write end-to-end smoke tests for task lifecycle',
            'description': (
                'Cover task creation, inline status updates, validation error states, '
                'and deletion confirmation flows.'
            ),
            'status': 'todo',
            'priority': 'medium',
            'due_date': today + timedelta(days=6),
            'estimated_hours': '7.5',
            'tags': 'qa, testing',
        },
        {
            'title': 'Fix timezone offset bug in due date picker',
            'description': (
                'Ensure ISO date strings selected in UTC-negative browsers do not shift '
                'by one day when persisted to the backend.'
            ),
            'status': 'in_progress',
            'priority': 'urgent',
            'due_date': today + timedelta(days=1),
            'estimated_hours': '3.0',
            'tags': 'bugfix, frontend',
        },
        {
            'title': 'Draft Q3 product roadmap summary deck',
            'description': (
                'Consolidate engineering velocity metrics, customer feedback themes, and '
                'planned platform milestones for leadership review.'
            ),
            'status': 'in_review',
            'priority': 'medium',
            'due_date': today + timedelta(days=4),
            'estimated_hours': '4.0',
            'tags': 'product, planning',
        },
        {
            'title': 'Upgrade Python dependencies and verify lockfile',
            'description': (
                'Audit installed packages for security advisories, bump patch versions, '
                'and run the full backend regression suite.'
            ),
            'status': 'todo',
            'priority': 'low',
            'due_date': today + timedelta(days=14),
            'estimated_hours': '2.5',
            'tags': 'maintenance, backend',
        },
        {
            'title': 'Standardize REST API validation error payloads',
            'description': (
                'Return consistent field-level error messages and status codes across all '
                'DRF serializers and viewsets.'
            ),
            'status': 'done',
            'priority': 'high',
            'due_date': today - timedelta(days=2),
            'estimated_hours': '3.5',
            'tags': 'api, drf, backend',
        },
        {
            'title': 'Create onboarding checklist for new engineers',
            'description': (
                'Document local environment setup, repository conventions, and architecture '
                'walkthrough links in the internal handbook.'
            ),
            'status': 'todo',
            'priority': 'low',
            'due_date': today + timedelta(days=18),
            'estimated_hours': '3.0',
            'tags': 'documentation, team',
        },
        {
            'title': 'Optimize frontend bundle splitting and lazy routes',
            'description': (
                'Configure route-level code splitting in Vite and inspect chunk sizes '
                'to keep initial load fast on mobile connections.'
            ),
            'status': 'in_progress',
            'priority': 'medium',
            'due_date': today + timedelta(days=5),
            'estimated_hours': '4.5',
            'tags': 'frontend, vite, performance',
        },
        {
            'title': 'Resolve accessibility contrast warnings on status badges',
            'description': (
                'Verify WCAG AA contrast ratios for all priority and status pills across '
                'light surfaces and keyboard focus rings.'
            ),
            'status': 'todo',
            'priority': 'high',
            'due_date': today - timedelta(days=2),
            'estimated_hours': '2.0',
            'tags': 'accessibility, design, ui',
        },
    ]


def seed_sample_tasks(task_model):
    """Create the 12 sample tasks idempotently without duplicating existing rows."""
    created_count = 0
    for item in get_sample_tasks():
        _, created = task_model.objects.get_or_create(
            title=item['title'],
            defaults={
                'description': item['description'],
                'status': item['status'],
                'priority': item['priority'],
                'due_date': item['due_date'],
                'estimated_hours': item['estimated_hours'],
                'tags': item['tags'],
            },
        )
        if created:
            created_count += 1
    return created_count


def unseed_sample_tasks(task_model):
    """Remove only the seeded sample tasks by exact title."""
    titles = [item['title'] for item in get_sample_tasks()]
    task_model.objects.filter(title__in=titles).delete()
