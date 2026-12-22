"""Idempotent sample team member definitions and seeding helper."""

from datetime import date


def get_sample_members():
    """Return 1 admin + 8 employee sample team members with static login credentials."""
    members = [
        {
            'full_name': 'Admin User',
            'email': 'admin@taskflow.io',
            'password': '12345678',
            'role': 'System Administrator',
            'user_role': 'admin',
            'department': 'engineering',
            'availability': 'active',
            'location': 'Head Office',
            'bio': 'Full system access. Assigns tasks to employees and oversees the workspace.',
            'joined_at': date(2022, 1, 1),
        },
    ]
    for i in range(1, 9):
        members.append({
            'full_name': f'Employee {i}',
            'email': f'employee{i}@taskflow.io',
            'password': '12345678',
            'role': f'Employee Role {i}',
            'user_role': 'employee',
            'department': ['engineering', 'design', 'product', 'qa', 'operations'][(i - 1) % 5],
            'availability': 'active',
            'location': f'Office {i}',
            'bio': f'Employee {i} can view and update only their own assigned tasks.',
            'joined_at': date(2023, 1 + (i % 12), 1 + (i % 28)),
        })
    return members


def seed_sample_members(member_model):
    """Create the admin + 8 employees idempotently using email as unique key."""
    model_fields = {f.name for f in member_model._meta.get_fields()}
    created_count = 0
    for item in get_sample_members():
        raw_defaults = {
            'full_name': item['full_name'],
            'password': item['password'],
            'role': item['role'],
            'user_role': item['user_role'],
            'department': item['department'],
            'availability': item['availability'],
            'location': item['location'],
            'bio': item['bio'],
            'joined_at': item['joined_at'],
        }
        defaults = {key: value for key, value in raw_defaults.items() if key in model_fields}
        member, created = member_model.objects.get_or_create(
            email=item['email'],
            defaults=defaults,
        )
        if created:
            created_count += 1
        elif 'password' in model_fields and not member.password:
            member.password = item['password']
            if 'user_role' in model_fields:
                member.user_role = item['user_role']
                member.save(update_fields=['password', 'user_role'])
            else:
                member.save(update_fields=['password'])
    return created_count


def unseed_sample_members(member_model):
    """Remove only the seeded admin + employees by email."""
    emails = [item['email'] for item in get_sample_members()]
    member_model.objects.filter(email__in=emails).delete()
