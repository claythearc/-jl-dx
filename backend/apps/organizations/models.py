"""
Organization models implementing ADR-001 (Multi-tenancy) and ADR-008 (Quotas).
"""
import uuid
from django.db import models
from django.utils.text import slugify


class Organization(models.Model):
    """
    Organization (tenant) model for multi-tenancy.
    Based on ADR-001: org_id filtering with Row-Level Security.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True, max_length=255)

    # GitHub App integration
    github_installation_id = models.BigIntegerField(null=True, blank=True, unique=True)

    # Subscription tier (ADR-008)
    TIER_CHOICES = [
        ('free', 'Free'),
        ('pro', 'Pro'),
        ('enterprise', 'Enterprise'),
        ('custom', 'Custom'),
    ]
    subscription_tier = models.CharField(max_length=20, choices=TIER_CHOICES, default='free')

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'organizations'
        ordering = ['name']
        indexes = [
            models.Index(fields=['slug']),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class OrganizationMember(models.Model):
    """
    Organization membership with role-based access control (ADR-007).
    """
    ROLE_CHOICES = [
        ('owner', 'Owner'),
        ('admin', 'Admin'),
        ('member', 'Member'),
        ('viewer', 'Viewer'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='members')
    user = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='memberships')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'organization_members'
        unique_together = ['organization', 'user']
        ordering = ['organization', '-created_at']
        indexes = [
            models.Index(fields=['organization']),
            models.Index(fields=['user']),
        ]

    def __str__(self):
        return f"{self.user.email} - {self.organization.name} ({self.role})"


class OrganizationQuota(models.Model):
    """
    Organization quotas for resource limiting (ADR-008).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.OneToOneField(Organization, on_delete=models.CASCADE, related_name='quota')

    # Subscription tier
    tier = models.CharField(max_length=20, default='free')

    # Scan quotas
    scans_limit_monthly = models.IntegerField(default=100)
    scans_used_monthly = models.IntegerField(default=0)

    # Storage quotas (in bytes)
    storage_limit_bytes = models.BigIntegerField(default=1073741824)  # 1GB
    storage_used_bytes = models.BigIntegerField(default=0)

    # Concurrency limits
    concurrent_scans_limit = models.IntegerField(default=2)

    # Quota period tracking
    quota_period_start = models.DateTimeField()
    quota_period_end = models.DateTimeField()

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'organization_quotas'
        indexes = [
            models.Index(fields=['organization']),
        ]

    def __str__(self):
        return f"Quota for {self.organization.name} ({self.tier})"

    @property
    def scans_remaining(self):
        """Calculate remaining scans for current period."""
        return max(0, self.scans_limit_monthly - self.scans_used_monthly)

    @property
    def storage_remaining_bytes(self):
        """Calculate remaining storage."""
        return max(0, self.storage_limit_bytes - self.storage_used_bytes)
