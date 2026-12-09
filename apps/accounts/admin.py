"""Admin for users, with role, district and phone."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .forms import AdminLoginForm
from .models import User

# The admin login counts failed attempts like the site login (LOGIN_FAILURE_LIMIT).
admin.site.login_form = AdminLoginForm


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Django's user admin plus the FosholGhori profile fields."""

    list_display = ("username", "role", "district", "phone", "is_staff", "is_active", "date_joined")
    list_filter = ("role", "is_staff", "is_active", "district__division")
    search_fields = ("username", "first_name", "last_name", "phone", "district__name_en")
    list_select_related = ("district",)
    autocomplete_fields = ("district",)
    fieldsets = BaseUserAdmin.fieldsets + (("FosholGhori profile", {"fields": ("role", "district", "phone")}),)
    add_fieldsets = BaseUserAdmin.add_fieldsets + (("FosholGhori profile", {"fields": ("role", "district", "phone")}),)
