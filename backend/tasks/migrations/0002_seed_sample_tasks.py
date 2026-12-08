"""Data migration to populate 12 initial sample tasks idempotently."""

from django.db import migrations

from tasks.seed_data import seed_sample_tasks, unseed_sample_tasks


def forwards(apps, schema_editor):
    Task = apps.get_model('tasks', 'Task')
    seed_sample_tasks(Task)


def backwards(apps, schema_editor):
    Task = apps.get_model('tasks', 'Task')
    unseed_sample_tasks(Task)


class Migration(migrations.Migration):

    dependencies = [
        ('tasks', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
