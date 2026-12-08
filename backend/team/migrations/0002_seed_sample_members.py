"""Data migration to populate 5 initial sample team members idempotently."""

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
        ('team', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
