from django.db import models
from django.contrib.auth.models import AbstractUser
import uuid

# default django user model fields + below fields
class User(AbstractUser):

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        WORKER = "WORKER", "Worker"
        USER = "USER", "User"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    email = models.EmailField(
        unique=True
    )

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.USER
    )

    organization_id = models.UUIDField(
        null=True,
        blank=True
    )

    phone_number = models.CharField(
        max_length=20,
        blank=True
    )

    avatar_url = models.URLField(
        blank=True
    )

    is_verified = models.BooleanField(
        default=False
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        db_table = "users"

    def __str__(self):
        return self.username