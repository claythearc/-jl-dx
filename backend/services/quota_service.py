"""
Quota management service implementing ADR-008.
"""
from django.db import transaction
from django.utils import timezone
from datetime import timedelta
from apps.organizations.models import OrganizationQuota
from apps.scans.models import Scan


class QuotaExceeded(Exception):
    """Raised when organization quota is exceeded."""
    pass


class QuotaService:
    """
    Manage organization quotas (ADR-008).
    """

    @staticmethod
    @transaction.atomic
    def check_scan_quota(org_id: str) -> dict:
        """
        Check if organization can start a new scan.
        Raises QuotaExceeded if limit reached.

        Returns:
            {
                'scans_remaining': int,
                'concurrent_scans_remaining': int,
            }
        """
        quota = OrganizationQuota.objects.select_for_update().get(organization_id=org_id)

        # Check if we need to reset monthly quota
        if timezone.now() >= quota.quota_period_end:
            quota.scans_used_monthly = 0
            quota.quota_period_start = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            # Next month
            next_month = quota.quota_period_start + timedelta(days=32)
            quota.quota_period_end = next_month.replace(day=1)
            quota.save()

        # Check monthly quota
        if quota.scans_used_monthly >= quota.scans_limit_monthly:
            raise QuotaExceeded(
                f"Monthly scan quota exceeded ({quota.scans_limit_monthly} scans). "
                f"Resets on {quota.quota_period_end.strftime('%Y-%m-%d')}."
            )

        # Check concurrent scans
        running_scans = Scan.objects.filter(
            project__organization_id=org_id,
            status='running'
        ).count()

        if running_scans >= quota.concurrent_scans_limit:
            raise QuotaExceeded(
                f"Concurrent scan limit exceeded ({quota.concurrent_scans_limit} scans). "
                f"Please wait for running scans to complete."
            )

        # Increment usage
        quota.scans_used_monthly += 1
        quota.save(update_fields=['scans_used_monthly', 'updated_at'])

        return {
            'scans_remaining': quota.scans_limit_monthly - quota.scans_used_monthly,
            'concurrent_scans_remaining': quota.concurrent_scans_limit - running_scans - 1,
        }

    @staticmethod
    def check_storage_quota(org_id: str, additional_bytes: int):
        """
        Check if adding storage would exceed quota.
        Raises QuotaExceeded if limit reached.
        """
        quota = OrganizationQuota.objects.get(organization_id=org_id)

        if quota.storage_used_bytes + additional_bytes > quota.storage_limit_bytes:
            raise QuotaExceeded(
                f"Storage quota exceeded. "
                f"Limit: {quota.storage_limit_bytes / 1e9:.2f} GB, "
                f"Used: {quota.storage_used_bytes / 1e9:.2f} GB"
            )

    @staticmethod
    def increment_storage(org_id: str, bytes_added: int):
        """Increment storage usage after uploading SARIF."""
        from django.db.models import F
        OrganizationQuota.objects.filter(organization_id=org_id).update(
            storage_used_bytes=F('storage_used_bytes') + bytes_added
        )

    @staticmethod
    def get_quota_usage(org_id: str) -> dict:
        """Get current quota usage for organization."""
        quota = OrganizationQuota.objects.get(organization_id=org_id)
        running_scans = Scan.objects.filter(
            project__organization_id=org_id,
            status='running'
        ).count()

        return {
            'tier': quota.tier,
            'scans': {
                'used': quota.scans_used_monthly,
                'limit': quota.scans_limit_monthly,
                'remaining': quota.scans_remaining,
                'resets_at': quota.quota_period_end.isoformat(),
            },
            'storage': {
                'used_bytes': quota.storage_used_bytes,
                'used_gb': round(quota.storage_used_bytes / 1e9, 2),
                'limit_bytes': quota.storage_limit_bytes,
                'limit_gb': round(quota.storage_limit_bytes / 1e9, 2),
                'remaining_gb': round(quota.storage_remaining_bytes / 1e9, 2),
            },
            'concurrent_scans': {
                'running': running_scans,
                'limit': quota.concurrent_scans_limit,
                'remaining': quota.concurrent_scans_limit - running_scans,
            },
        }
