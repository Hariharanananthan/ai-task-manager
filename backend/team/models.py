"""Team member domain models."""

from django.db import models


class TeamMember(models.Model):
    """Represents a member of the organization directory (independent of tasks)."""

    class Department(models.TextChoices):
        ENGINEERING = 'engineering', 'Engineering'
        DESIGN = 'design', 'Design'
        PRODUCT = 'product', 'Product'
        QA = 'qa', 'QA & Testing'
        OPERATIONS = 'operations', 'Operations'

    class Availability(models.TextChoices):
        ACTIVE = 'active', 'Active'
        BUSY = 'busy', 'In Focus'
        AWAY = 'away', 'Away'

    full_name = models.CharField(max_length=120)
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=120)
    department = models.CharField(
        max_length=30,
        choices=Department.choices,
        default=Department.ENGINEERING,
        db_index=True,
    )
    availability = models.CharField(
        max_length=20,
        choices=Availability.choices,
        default=Availability.ACTIVE,
    )
    location = models.CharField(max_length=100, blank=True, default='')
    bio = models.TextField(blank=True, default='')
    joined_at = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['full_name', 'id']

    def __str__(self):
        return f'{self.full_name} - {self.role}'
