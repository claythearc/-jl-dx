"""
User models implementing ADR-007: Authentication & Authorization.
"""
import uuid
import hashlib
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.utils import timezone


class UserManager(BaseUserManager):
    """Custom user manager for email-based authentication."""

    def create_user(self, email, password=None, **extra_fields):
        """Create and save a regular user."""
        if not email:
            raise ValueError('Users must have an email address')

        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """Create and save a superuser."""
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True')

        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom user model using email as the unique identifier.
    Based on ADR-007: JWT authentication with email login.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, db_index=True)
    name = models.CharField(max_length=255)

    # GitHub OAuth fields
    github_id = models.BigIntegerField(null=True, blank=True, unique=True)
    github_username = models.CharField(max_length=255, null=True, blank=True)

    # Django admin fields
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_login = models.DateTimeField(null=True, blank=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['name']

    class Meta:
        db_table = 'users'
        ordering = ['-created_at']

    def __str__(self):
        return self.email

    def get_full_name(self):
        return self.name

    def get_short_name(self):
        return self.name.split()[0] if self.name else self.email


class RefreshToken(models.Model):
    """
    Refresh tokens for JWT authentication (ADR-007).
    Stored in database for revocation support.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='refresh_tokens')
    token_hash = models.CharField(max_length=64, unique=True, db_index=True)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    last_used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'refresh_tokens'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'revoked_at']),
            models.Index(fields=['expires_at'], condition=models.Q(revoked_at__isnull=True)),
        ]

    def __str__(self):
        return f"RefreshToken for {self.user.email}"

    def is_valid(self):
        """Check if token is still valid."""
        return (
            self.revoked_at is None and
            self.expires_at > timezone.now()
        )

    def revoke(self):
        """Revoke this refresh token."""
        self.revoked_at = timezone.now()
        self.save(update_fields=['revoked_at'])

    @staticmethod
    def hash_token(token: str) -> str:
        """Hash a token for storage."""
        return hashlib.sha256(token.encode()).hexdigest()


class APIKey(models.Model):
    """
    API keys for programmatic access (ADR-007).
    Used for CI/CD integrations and automated scans.
    """
    SCOPE_CHOICES = [
        ('read:scans', 'Read Scans'),
        ('write:scans', 'Write Scans'),
        ('read:findings', 'Read Findings'),
        ('admin', 'Admin Access'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    org = models.ForeignKey('organizations.Organization', on_delete=models.CASCADE, related_name='api_keys')
    name = models.CharField(max_length=255)  # e.g., "CI/CD Pipeline", "GitHub Actions"
    key_hash = models.CharField(max_length=64, unique=True, db_index=True)
    key_prefix = models.CharField(max_length=20)  # First chars for identification
    scopes = models.JSONField(default=list)  # List of allowed scopes
    last_used_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'api_keys'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['org', 'revoked_at']),
        ]

    def __str__(self):
        return f"{self.name} ({self.key_prefix}...)"

    def is_valid(self):
        """Check if API key is still valid."""
        if self.revoked_at is not None:
            return False
        if self.expires_at and self.expires_at < timezone.now():
            return False
        return True

    def revoke(self):
        """Revoke this API key."""
        self.revoked_at = timezone.now()
        self.save(update_fields=['revoked_at'])

    @staticmethod
    def hash_key(key: str) -> str:
        """Hash an API key for storage."""
        return hashlib.sha256(key.encode()).hexdigest()
