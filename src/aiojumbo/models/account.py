"""Models for changes to the Jumbo account."""

from dataclasses import dataclass, field, fields
from typing import Any

from mashumaro import field_options
from mashumaro.mixins.orjson import DataClassORJSONMixin

from aiojumbo.models.common import ResponseEnum


class AddressType(ResponseEnum):
    """What an address of the customer is used for."""

    DELIVERY = "DELIVERY"
    BILLING = "BILLING"
    HOME = "HOME"
    UNKNOWN = "UNKNOWN"


@dataclass(kw_only=True)
class CustomerAddress(DataClassORJSONMixin):
    """An address to store on the account."""

    street: str
    postal_code: str = field(metadata=field_options(alias="postalCode"))
    house_number: int | str = field(metadata=field_options(alias="houseNumber"))
    city: str
    addition: str | None = None
    country: str = "NL"
    type_code: AddressType = field(default=AddressType.DELIVERY, metadata=field_options(alias="typeCode"))

    def to_input(self) -> dict[str, Any]:
        """Return the address the way the Jumbo API expects it."""
        return {
            "street": self.street,
            "postalCode": self.postal_code,
            "houseNumber": self.house_number,
            "city": self.city,
            "addition": self.addition,
            "country": self.country,
            "typeCode": self.type_code,
        }


@dataclass(kw_only=True)
class FoundAddress(DataClassORJSONMixin):
    """An address found for a postal code and house number."""

    street: str | None = None
    postal_code: str | None = field(default=None, metadata=field_options(alias="postalCode"))
    house_number: str | None = field(default=None, metadata=field_options(alias="houseNumber"))
    addition: str | None = None
    city: str | None = None
    latitude: float | None = None
    longitude: float | None = None


@dataclass(kw_only=True)
class NewsletterPreferences(DataClassORJSONMixin):
    """Which newsletters the customer receives."""

    inspiration: bool
    ecom: bool
    extras: bool


@dataclass(kw_only=True)
class PushNotificationPreferences(DataClassORJSONMixin):
    """Which push notifications the customer receives; transactional ones are about orders."""

    transactional: bool
    inspiration: bool
    ecom: bool
    extras: bool


@dataclass(kw_only=True)
class DietaryPreferences(DataClassORJSONMixin):
    """Allergens the customer wants to be warned about; flags that are None are left unchanged on an update."""

    active: bool | None = None
    no_lactose: bool | None = field(default=None, metadata=field_options(alias="noLactose"))
    no_gluten: bool | None = field(default=None, metadata=field_options(alias="noGluten"))
    no_milk: bool | None = field(default=None, metadata=field_options(alias="noMilk"))
    no_wheat: bool | None = field(default=None, metadata=field_options(alias="noWheat"))
    no_treenut: bool | None = field(default=None, metadata=field_options(alias="noTreenut"))
    no_soy: bool | None = field(default=None, metadata=field_options(alias="noSoy"))
    no_peanut: bool | None = field(default=None, metadata=field_options(alias="noPeanut"))
    no_crustacean: bool | None = field(default=None, metadata=field_options(alias="noCrustacean"))
    no_egg: bool | None = field(default=None, metadata=field_options(alias="noEgg"))
    no_molluscs: bool | None = field(default=None, metadata=field_options(alias="noMolluscs"))
    no_fish: bool | None = field(default=None, metadata=field_options(alias="noFish"))
    no_sulphites: bool | None = field(default=None, metadata=field_options(alias="noSulphites"))
    no_lupin: bool | None = field(default=None, metadata=field_options(alias="noLupin"))
    no_mustard: bool | None = field(default=None, metadata=field_options(alias="noMustard"))
    no_sesame: bool | None = field(default=None, metadata=field_options(alias="noSesame"))
    no_celery: bool | None = field(default=None, metadata=field_options(alias="noCelery"))

    def to_variables(self) -> dict[str, bool]:
        """Return the flags that are set, under the names the Jumbo API uses."""
        flags = {flag.metadata.get("alias", flag.name): getattr(self, flag.name) for flag in fields(self)}
        return {name: value for name, value in flags.items() if value is not None}


@dataclass(kw_only=True)
class FavoriteStore(DataClassORJSONMixin):
    """The favourite store of the customer."""

    name: str | None = None
    city: str | None = None
    complex_number: str | None = field(default=None, metadata=field_options(alias="complexNumber"))
