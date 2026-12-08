"""Idempotent sample team member definitions and seeding helper."""

from datetime import date


def get_sample_members():
    """Return 5 realistic sample team members."""
    return [
        {
            'full_name': 'Elena Rostova',
            'email': 'elena.rostova@taskflow.io',
            'role': 'Staff Backend Engineer',
            'department': 'engineering',
            'availability': 'active',
            'location': 'Berlin, Germany',
            'bio': 'Leads API architecture, database performance, and service reliability.',
            'joined_at': date(2023, 3, 15),
        },
        {
            'full_name': 'Marcus Vance',
            'email': 'marcus.vance@taskflow.io',
            'role': 'Senior Product Designer',
            'department': 'design',
            'availability': 'busy',
            'location': 'Toronto, Canada',
            'bio': 'Owns the design system, interaction patterns, and accessibility standards.',
            'joined_at': date(2023, 7, 10),
        },
        {
            'full_name': 'Priya Nair',
            'email': 'priya.nair@taskflow.io',
            'role': 'Technical Product Manager',
            'department': 'product',
            'availability': 'active',
            'location': 'Austin, USA',
            'bio': 'Coordinates roadmap planning, stakeholder alignment, and release milestones.',
            'joined_at': date(2022, 11, 1),
        },
        {
            'full_name': 'David Kim',
            'email': 'david.kim@taskflow.io',
            'role': 'Lead QA Automation Engineer',
            'department': 'qa',
            'availability': 'active',
            'location': 'Seattle, USA',
            'bio': 'Maintains end-to-end test suites, release verification, and regression checks.',
            'joined_at': date(2024, 1, 22),
        },
        {
            'full_name': 'Sofia Alvarez',
            'email': 'sofia.alvarez@taskflow.io',
            'role': 'Platform Operations Lead',
            'department': 'operations',
            'availability': 'away',
            'location': 'Madrid, Spain',
            'bio': 'Oversees cloud infrastructure, observability, and deployment pipelines.',
            'joined_at': date(2024, 5, 6),
        },
    ]


def seed_sample_members(member_model):
    """Create the 5 sample team members idempotently using email as unique key."""
    created_count = 0
    for item in get_sample_members():
        _, created = member_model.objects.get_or_create(
            email=item['email'],
            defaults={
                'full_name': item['full_name'],
                'role': item['role'],
                'department': item['department'],
                'availability': item['availability'],
                'location': item['location'],
                'bio': item['bio'],
                'joined_at': item['joined_at'],
            },
        )
        if created:
            created_count += 1
    return created_count


def unseed_sample_members(member_model):
    """Remove only the seeded sample team members by email."""
    emails = [item['email'] for item in get_sample_members()]
    member_model.objects.filter(email__in=emails).delete()
