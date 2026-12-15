from datetime import date

import factory

from apps.contracts.models import Contract
from apps.members.tests.factories import MemberFactory
from apps.properties.tests.factories import UnitFactory


class ContractFactory(factory.django.DjangoModelFactory):
    """Creates a contract directly (bypassing the booking service)."""

    class Meta:
        model = Contract

    member = factory.SubFactory(MemberFactory)
    unit = factory.SubFactory(UnitFactory)
    start_date = date(2026, 1, 1)
    end_date = date(2026, 12, 31)
    monthly_rent = factory.SelfAttribute("unit.monthly_rent")
