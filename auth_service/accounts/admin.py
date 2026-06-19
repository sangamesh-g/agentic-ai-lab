from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):

    fieldsets = UserAdmin.fieldsets + (
        (
            "Custom Fields",
            {
                "fields": (
                    "role",
                    "organization_id",
                    "phone_number",
                    "avatar_url",
                    "is_verified",
                )
            },
        ),
    )

    list_display = (
        "username",
        "email",
        "role",
        "is_verified",
        "is_staff",
        "is_superuser",
    )

    search_fields = (
        "username",
        "email",
    )