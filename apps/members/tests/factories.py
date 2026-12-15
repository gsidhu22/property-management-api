import factory

from apps.members.models import Member


class MemberFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Member

    full_name = factory.Sequence(lambda n: f"Tenant {n}")
    email = factory.Sequence(lambda n: f"tenant{n}@example.com")
