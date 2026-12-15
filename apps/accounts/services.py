from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.db import transaction

STAFF_GROUP_NAME = "Property Managers"
STAFF_GROUP_APPS = ["properties", "members", "contracts"]

User = get_user_model()


def get_staff_group() -> Group:
    """Return the default staff group, granting it every permission on the domain apps.

    This lets any registered staff user manage domain data in the Django admin
    as well as through the API.
    """
    group, _ = Group.objects.get_or_create(name=STAFF_GROUP_NAME)
    perms = Permission.objects.filter(content_type__app_label__in=STAFF_GROUP_APPS)
    group.permissions.add(*perms)
    return group


@transaction.atomic
def register_staff_user(*, email: str, password: str, **extra_fields) -> User:
    user = User.objects.create_user(email=email, password=password, **extra_fields)
    user.groups.add(get_staff_group())
    return user
