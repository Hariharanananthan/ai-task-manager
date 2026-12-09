"""Serializers and validation logic for the team app."""

from rest_framework import serializers

from .models import TeamMember


class LoginSerializer(serializers.Serializer):
    """Validates email/password login credentials."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')
        try:
            member = TeamMember.objects.get(email=email)
        except TeamMember.DoesNotExist:
            raise serializers.ValidationError('Invalid email or password.')
        if member.password != password:
            raise serializers.ValidationError('Invalid email or password.')
        attrs['member'] = member
        return attrs


class TeamMemberSerializer(serializers.ModelSerializer):
    """Validates and serializes TeamMember directory records."""

    department_label = serializers.CharField(source='get_department_display', read_only=True)
    availability_label = serializers.CharField(source='get_availability_display', read_only=True)
    user_role_label = serializers.CharField(source='get_user_role_display', read_only=True)

    class Meta:
        model = TeamMember
        fields = [
            'id',
            'full_name',
            'email',
            'role',
            'user_role',
            'user_role_label',
            'department',
            'department_label',
            'availability',
            'availability_label',
            'location',
            'bio',
            'joined_at',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def validate_full_name(self, value):
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise serializers.ValidationError('Full name must be at least 2 characters long.')
        return cleaned

    def validate_email(self, value):
        return value.strip().lower()

    def validate_role(self, value):
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise serializers.ValidationError('Role must be at least 2 characters long.')
        return cleaned
