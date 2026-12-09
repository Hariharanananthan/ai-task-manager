"""Data migration to seed admin + 8 employees with static login credentials."""

from django.db import migrations

from team.seed_data import seed_sample_members, unseed_sample_members


def forwards(apps, schema_editor):
    TeamMember = apps.get_model('team', 'TeamMember')
    seed_sample_members(TeamMember)


def backwards(apps, schema_editor):
    TeamMember = apps.get_model('team', 'TeamMember')
    unseed_sample_members(TeamMember)


class Migration(migrations.Migration):

    dependencies = [
        ('team', '0003_teammember_auth_token_teammember_password_and_more'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
