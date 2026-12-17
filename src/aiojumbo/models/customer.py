"""Models for the Jumbo customer."""

from dataclasses import dataclass, field

from mashumaro import field_options
from mashumaro.mixins.orjson import DataClassORJSONMixin

from aiojumbo.models.account import CustomerAddress
from aiojumbo.models.common import LoyaltyCard, ResponseEnum


@dataclass(kw_only=True)
class CustomerName(DataClassORJSONMixin):
    """Name of a customer."""

    first_name: str | None = field(default=None, metadata=field_options(alias="firstName"))
    middle_name: str | None = field(default=None, metadata=field_options(alias="middleName"))
    last_name: str | None = field(default=None, metadata=field_options(alias="lastName"))


@dataclass(kw_only=True)
class ContactInformation(DataClassORJSONMixin):
    """Contact information of a customer."""

    name: CustomerName | None = None
    email: str | None = None
    addresses: list[CustomerAddress] = field(default_factory=list)


@dataclass(kw_only=True)
class HomeStore(DataClassORJSONMixin):
    """Favourite store of a customer."""

    complex_number: str | None = field(default=None, metadata=field_options(alias="complexNumber"))
    name: str | None = None
    city: str | None = None


@dataclass(kw_only=True)
class StorePreference(DataClassORJSONMixin):
    """Store preference of a customer."""

    home_store: HomeStore | None = field(default=None, metadata=field_options(alias="homeStore"))


@dataclass(kw_only=True)
class CommunicationPreference(DataClassORJSONMixin):
    """How Jumbo communicates about deliveries."""

    delivery_note: str | None = field(default=None, metadata=field_options(alias="deliveryNote"))


@dataclass(kw_only=True)
class CustomerPreference(DataClassORJSONMixin):
    """Preferences of a customer."""

    communication: CommunicationPreference | None = None
    store: StorePreference | None = None


@dataclass(kw_only=True)
class Customer(DataClassORJSONMixin):
    """A customer."""

    contact_information: ContactInformation | None = field(default=None, metadata=field_options(alias="contactInformation"))
    customer_preference: CustomerPreference | None = field(default=None, metadata=field_options(alias="customerPreference"))

    @property
    def name(self) -> CustomerName | None:
        """Return the name of the customer."""
        return self.contact_information.name if self.contact_information else None

    @property
    def email(self) -> str | None:
        """Return the email address of the customer."""
        return self.contact_information.email if self.contact_information else None

    @property
    def home_store(self) -> HomeStore | None:
        """Return the favourite store of the customer."""
        return self.customer_preference.store.home_store if self.customer_preference and self.customer_preference.store else None


@dataclass(kw_only=True)
class ProfileName(DataClassORJSONMixin):
    """Name on a loyalty profile."""

    given_name: str | None = field(default=None, metadata=field_options(alias="givenName"))


@dataclass(kw_only=True)
class Profile(DataClassORJSONMixin):
    """Loyalty profile of a customer."""

    customer_id: str | None = field(default=None, metadata=field_options(alias="customerId"))
    type: str | None = None
    name: ProfileName | None = None
    email: str | None = None
    loyalty_card: LoyaltyCard | None = field(default=None, metadata=field_options(alias="loyaltyCard"))


class PackingState(ResponseEnum):
    """Whether a personal promotion has been unwrapped."""

    NONPACKED = "NONPACKED"
    PACKED = "PACKED"
    UNPACKED = "UNPACKED"
    UNKNOWN = "UNKNOWN"


@dataclass(kw_only=True)
class CustomerPromotion(DataClassORJSONMixin):
    """A personal promotion; the unit of the amounts is not known."""

    id: str
    title: str | None = None
    description: str | None = None
    active: bool | None = None
    can_be_redeemed: bool | None = field(default=None, metadata=field_options(alias="canBeRedeemed"))
    employee_promotion: bool | None = field(default=None, metadata=field_options(alias="employeePromotion"))
    packing_state: PackingState | None = field(default=None, metadata=field_options(alias="packingState"))
    spend_type: str | None = field(default=None, metadata=field_options(alias="spendType"))
    start_date: str | None = field(default=None, metadata=field_options(alias="startDate"))
    expiration_date: str | None = field(default=None, metadata=field_options(alias="expirationDate"))
    personalized_start_date: str | None = field(default=None, metadata=field_options(alias="personalizedStartDate"))
    personalized_end_date: str | None = field(default=None, metadata=field_options(alias="personalizedEndDate"))
    minimum_spent: float | None = field(default=None, metadata=field_options(alias="minimumSpent"))
    percentage_discount: float | None = field(default=None, metadata=field_options(alias="percentageDiscount"))
    euros_discount: float | None = field(default=None, metadata=field_options(alias="eurosDiscount"))
    extra_money_amount: float | None = field(default=None, metadata=field_options(alias="extraMoneyAmount"))
