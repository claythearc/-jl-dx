"""
Project and Branch models implementing ADR-006 (Data Model Normalization).
"""
import uuid
from django.db import models


class Project(models.Model):
    """
    Project (repository) model.
    Based on ADR-006: Normalized schema with org_id for multi-tenancy.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    org_id = models.UUIDField(db_index=True)  # Denormalized for RLS
    organization = models.ForeignKey('organizations.Organization', on_delete=models.CASCADE, related_name='projects')

    name = models.CharField(max_length=255)
    repo_url = models.URLField(max_length=500)
    default_branch = models.CharField(max_length=255, default='main')
    is_active = models.BooleanField(default=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'projects'
        unique_together = ['organization', 'repo_url']
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['org_id', 'created_at']),
        ]

    def __str__(self):
        return f"{self.organization.name}/{self.name}"

    def save(self, *args, **kwargs):
        if not self.org_id:
            self.org_id = self.organization_id
        super().save(*args, **kwargs)


class Branch(models.Model):
    """
    Branch model for normalized branch tracking (ADR-006).
    Based on ADR-006: Normalized branches table instead of JSONB array.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='branches')

    name = models.CharField(max_length=255)
    last_commit_sha = models.CharField(max_length=40, null=True, blank=True)
    last_scanned_at = models.DateTimeField(null=True, blank=True)

    # Aggregated metrics
    finding_count = models.IntegerField(default=0)
    critical_finding_count = models.IntegerField(default=0)
    high_finding_count = models.IntegerField(default=0)

    # Lifecycle
    is_default = models.BooleanField(default=False)
    is_protected = models.BooleanField(default=False)
    archived_at = models.DateTimeField(null=True, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'branches'
        unique_together = ['project', 'name']
        ordering = ['-last_scanned_at']
        indexes = [
            models.Index(fields=['project', 'name']),
            models.Index(fields=['project', '-last_scanned_at'], name='idx_branches_last_scanned'),
        ]

    def __str__(self):
        return f"{self.project.name}:{self.name}"

    @property
    def is_archived(self):
        """Check if branch is archived."""
        return self.archived_at is not None
