from django.db import models
from django.db.models.functions import Lower

from apps.common.models import TimeStampedModel


class Member(TimeStampedModel):
    """A tenant who can be assigned to a unit under a contract."""

    full_name = models.CharField(max_length=255)
    email = models.EmailField()

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(Lower("email"), name="members_member_email_ci_unique"),
        ]

    def __str__(self):
        return f"{self.full_name} <{self.email}>"
