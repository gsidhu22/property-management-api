from decimal import Decimal

import factory

from apps.properties.models import Property, Unit


class PropertyFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Property

    name = factory.Sequence(lambda n: f"Property {n}")
    address = factory.Sequence(lambda n: f"{n} Orchard Road, Singapore")


class UnitFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Unit

    property = factory.SubFactory(PropertyFactory)
    unit_number = factory.Sequence(lambda n: f"{100 + n}")
    monthly_rent = Decimal("1500.00")
