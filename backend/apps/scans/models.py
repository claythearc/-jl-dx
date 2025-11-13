"""
Scan models implementing ADR-003 (Real-time) and ADR-005 (SARIF Storage).
"""
import uuid
from django.db import models


class Scan(models.Model):
    """
    Security scan model.
    Based on ADR-005: SARIF summary in DB, full SARIF in S3.
    Based on ADR-003: Real-time progress tracking via SSE.
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    org_id = models.UUIDField(db_index=True)  # Denormalized for RLS
    project = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='scans')
    branch = models.ForeignKey('projects.Branch', on_delete=models.CASCADE, related_name='scans')

    commit_sha = models.CharField(max_length=40)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    # SARIF data (ADR-005: Summary in DB, full file in S3)
    sarif_summary = models.JSONField(null=True, blank=True)
    # Example structure:
    # {
    #   "tool": {"name": "semgrep", "version": "1.45.0"},
    #   "rules_count": 250,
    #   "results_count": 42,
    #   "scan_duration_seconds": 12.5
    # }
    sarif_url = models.TextField(null=True, blank=True)  # s3://bucket/org_id/scan_id.sarif

    # Progress tracking (ADR-003: Real-time SSE)
    progress_percentage = models.IntegerField(default=0)
    current_step = models.TextField(null=True, blank=True)
    error_message = models.TextField(null=True, blank=True)

    # Timestamps
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'scans'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['org_id', 'project', '-created_at']),
            models.Index(fields=['branch', '-created_at']),
            models.Index(fields=['status'], condition=models.Q(status__in=['pending', 'running'])),
        ]

    def __str__(self):
        return f"Scan {self.id} - {self.project.name}:{self.branch.name} ({self.status})"

    def save(self, *args, **kwargs):
        if not self.org_id:
            self.org_id = self.project.org_id
        super().save(*args, **kwargs)

    @property
    def is_terminal(self):
        """Check if scan is in a terminal state."""
        return self.status in ['completed', 'failed', 'cancelled']

    @property
    def is_running(self):
        """Check if scan is currently running."""
        return self.status == 'running'
