from django.db import models


class Platform(models.Model):
    """API-owned table. The dashboard only administers it."""

    name = models.CharField(max_length=255)
    api_key_hash = models.CharField(max_length=64, unique=True)
    active = models.BooleanField(default=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "api_clients"
        managed = False
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def is_expired(self):
        from django.utils import timezone

        return self.expires_at is not None and self.expires_at <= timezone.now()


class LegacyUser(models.Model):
    """Read-only view of accounts owned by the legacy Run.codes portal."""

    email = models.CharField(max_length=255, primary_key=True)
    name = models.CharField(max_length=255)
    type = models.IntegerField()
    confirmed = models.BooleanField()

    class Meta:
        db_table = "users"
        managed = False
        ordering = ["name", "email"]

    @property
    def is_professor(self):
        return self.confirmed and self.type == 2


class TeacherCredential(models.Model):
    """A future API credential delegated by one Run.codes professor to one platform."""

    platform_id = models.IntegerField(db_index=True)
    teacher_email = models.CharField(max_length=255, db_index=True)
    label = models.CharField(max_length=255, blank=True)
    token_hash = models.CharField(max_length=64, unique=True)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "integration_teacher_credentials"
        managed = False
        ordering = ["-created_at"]

    @property
    def platform(self):
        return Platform.objects.filter(id=self.platform_id).first()

    @property
    def teacher(self):
        return LegacyUser.objects.filter(email=self.teacher_email).first()
