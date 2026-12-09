"""Team member domain models."""

import uuid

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

    class Role(models.TextChoices):
        ADMIN = 'admin', 'Admin'
        EMPLOYEE = 'employee', 'Employee'

    full_name = models.CharField(max_length=120)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=128, default='')
    role = models.CharField(max_length=120)
    user_role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.EMPLOYEE,
        db_index=True,
    )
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
    auth_token = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['full_name', 'id']

    def __str__(self):
        return f'{self.full_name} - {self.role}'

    def generate_auth_token(self):
        self.auth_token = uuid.uuid4().hex
        self.save(update_fields=['auth_token'])
        return self.auth_token

    def clear_auth_token(self):
        self.auth_token = None
        self.save(update_fields=['auth_token'])

    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False
