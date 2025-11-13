"""
SARIF storage service implementing ADR-005 (Hybrid DB + S3).
"""
import boto3
import json
import logging
from botocore.exceptions import ClientError
from django.conf import settings

logger = logging.getLogger(__name__)


class SarifStorage:
    """
    SARIF storage manager for S3.
    Based on ADR-005: Full SARIF in S3, parsed findings in DB.
    """

    def __init__(self):
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION
        )
        self.bucket = settings.SARIF_BUCKET

    def upload_sarif(self, org_id: str, scan_id: str, sarif_data: dict) -> str:
        """
        Upload SARIF to S3.

        Args:
            org_id: Organization UUID
            scan_id: Scan UUID
            sarif_data: SARIF dict or JSON string

        Returns:
            S3 URL (s3://bucket/org_id/scan_id.sarif)
        """
        # Ensure sarif_data is dict
        if isinstance(sarif_data, str):
            sarif_data = json.loads(sarif_data)

        # Construct S3 key: org_id/scan_id.sarif
        key = f"{org_id}/{scan_id}.sarif"

        try:
            # Upload to S3
            self.s3_client.put_object(
                Bucket=self.bucket,
                Key=key,
                Body=json.dumps(sarif_data, indent=2),
                ContentType='application/json',
                Metadata={
                    'org_id': str(org_id),
                    'scan_id': str(scan_id),
                }
            )

            logger.info(f"Uploaded SARIF to S3: s3://{self.bucket}/{key}")
            return f"s3://{self.bucket}/{key}"

        except ClientError as e:
            logger.error(f"Failed to upload SARIF to S3: {e}")
            raise

    def get_presigned_url(self, sarif_url: str, expiration: int = 3600) -> str:
        """
        Generate presigned URL for downloading SARIF.

        Args:
            sarif_url: S3 URL (s3://bucket/key)
            expiration: URL validity in seconds (default 1 hour)

        Returns:
            HTTPS presigned URL
        """
        # Parse S3 URL
        parts = sarif_url.replace('s3://', '').split('/', 1)
        bucket = parts[0]
        key = parts[1]

        try:
            url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={'Bucket': bucket, 'Key': key},
                ExpiresIn=expiration
            )
            return url

        except ClientError as e:
            logger.error(f"Failed to generate presigned URL: {e}")
            raise

    def download_sarif(self, sarif_url: str) -> dict:
        """
        Download SARIF from S3.

        Args:
            sarif_url: S3 URL (s3://bucket/key)

        Returns:
            SARIF dict
        """
        # Parse S3 URL
        parts = sarif_url.replace('s3://', '').split('/', 1)
        bucket = parts[0]
        key = parts[1]

        try:
            response = self.s3_client.get_object(Bucket=bucket, Key=key)
            sarif_json = response['Body'].read().decode('utf-8')
            return json.loads(sarif_json)

        except ClientError as e:
            logger.error(f"Failed to download SARIF from S3: {e}")
            raise

    def delete_sarif(self, sarif_url: str):
        """Delete SARIF file from S3."""
        parts = sarif_url.replace('s3://', '').split('/', 1)
        bucket = parts[0]
        key = parts[1]

        try:
            self.s3_client.delete_object(Bucket=bucket, Key=key)
            logger.info(f"Deleted SARIF from S3: {sarif_url}")

        except ClientError as e:
            logger.error(f"Failed to delete SARIF from S3: {e}")
            raise
