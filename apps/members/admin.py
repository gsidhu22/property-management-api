from django.contrib import admin

from .models import Member


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ["id", "full_name", "email", "created_at"]
    search_fields = ["full_name", "email"]
