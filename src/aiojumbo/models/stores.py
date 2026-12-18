"""Models for Jumbo stores."""

from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time
from zoneinfo import ZoneInfo

from mashumaro import field_options
from mashumaro.mixins.orjson import DataClassORJSONMixin

from aiojumbo.models.common import ResponseEnum
from aiojumbo.models.orders import Address

STORE_TIME_ZONE = ZoneInfo("Europe/Amsterdam")

_WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


class StoreLocationType(ResponseEnum):
    """Kind of location: a supermarket, a pick-up point or both."""

    SUPERMARKET = "SUPERMARKET"
    PICK_UP_POINT = "PICK_UP_POINT"
    SUPERMARKET_PICK_UP_POINT = "SUPERMARKET_PICK_UP_POINT"
    UNKNOWN = "UNKNOWN"


@dataclass(kw_only=True)
class OpeningTime(DataClassORJSONMixin):
    """Regular opening hours of one weekday, as UTC times of day such as "07:00:00.000Z"."""

    opens_at: str | None = field(default=None, metadata=field_options(alias="opensAt"))
    closes_at: str | None = field(default=None, metadata=field_options(alias="closesAt"))


@dataclass(kw_only=True)
class OpeningHoursException(DataClassORJSONMixin):
    """Different opening hours on one day, such as a holiday.

    Without `starts_on` the store is closed on the day `ends_on` falls on (Jumbo sends 00:01 that day).
    """

    starts_on: datetime | None = field(default=None, metadata=field_options(alias="startsOn"))
    ends_on: datetime | None = field(default=None, metadata=field_options(alias="endsOn"))
    reason: str | None = None

    def falls_on(self, day: date) -> bool:
        """Return whether the exception is about this day in the time zone of the stores."""
        return any(moment is not None and moment.astimezone(STORE_TIME_ZONE).date() == day for moment in (self.starts_on, self.ends_on))


@dataclass(frozen=True, kw_only=True)
class StoreDay:
    """Opening hours of a store on one date, in the time zone of the stores; both times are None when it is closed."""

    day: date
    opens_at: datetime | None
    closes_at: datetime | None
    special: bool = False
    reason: str | None = None

    @property
    def closed(self) -> bool:
        """Return whether the store is closed the whole day."""
        return self.opens_at is None or self.closes_at is None

    def is_open_at(self, moment: datetime) -> bool:
        """Return whether the store is open at a moment (a datetime with a time zone)."""
        return self.opens_at is not None and self.closes_at is not None and self.opens_at <= moment < self.closes_at


def _local_time(day: date, utc_time: str | None) -> datetime | None:
    if not utc_time:
        return None
    return datetime.combine(day, time.fromisoformat(utc_time)).replace(tzinfo=UTC).astimezone(STORE_TIME_ZONE)


@dataclass(kw_only=True)
class OpeningHours(DataClassORJSONMixin):
    """Regular opening hours per weekday and the exceptions in the coming weeks."""

    monday: OpeningTime | None = None
    tuesday: OpeningTime | None = None
    wednesday: OpeningTime | None = None
    thursday: OpeningTime | None = None
    friday: OpeningTime | None = None
    saturday: OpeningTime | None = None
    sunday: OpeningTime | None = None
    exceptions: list[OpeningHoursException] = field(default_factory=list)

    def regular(self, day: date) -> OpeningTime | None:
        """Return the regular opening hours of the weekday of a date."""
        opening_time: OpeningTime | None = getattr(self, _WEEKDAYS[day.weekday()])
        return opening_time

    def for_date(self, day: date) -> StoreDay:
        """Return the opening hours on a date, with the exception for that day if there is one.

        This reads the hours the way the Jumbo app does: an exception replaces the regular hours of the day it falls on.
        """
        regular = self.regular(day) or OpeningTime()
        exception = next((exception for exception in self.exceptions or [] if exception.falls_on(day)), None)
        if exception is None:
            return StoreDay(day=day, opens_at=_local_time(day, regular.opens_at), closes_at=_local_time(day, regular.closes_at))
        if exception.starts_on is None:
            return StoreDay(day=day, opens_at=None, closes_at=None, special=True, reason=exception.reason)
        closes_at = exception.ends_on.astimezone(STORE_TIME_ZONE) if exception.ends_on else _local_time(day, regular.closes_at)
        return StoreDay(day=day, opens_at=exception.starts_on.astimezone(STORE_TIME_ZONE), closes_at=closes_at, special=True, reason=exception.reason)


@dataclass(kw_only=True)
class StoreAddressLocation(DataClassORJSONMixin):
    """Address and coordinates of a store."""

    address: Address | None = None
    latitude: float | None = None
    longitude: float | None = None


@dataclass(kw_only=True)
class StoreFacilities(DataClassORJSONMixin):
    """What a store offers besides groceries."""

    location_type: StoreLocationType | None = field(default=None, metadata=field_options(alias="locationType"))
    cooking_studio: bool | None = field(default=None, metadata=field_options(alias="cookingStudio"))
    dry_cleaning: bool | None = field(default=None, metadata=field_options(alias="dryCleaning"))
    flowers: bool | None = None
    kitchen: bool | None = None
    liquor_service: bool | None = field(default=None, metadata=field_options(alias="liquorService"))
    parking: str | None = None
    pharmacy: bool | None = None
    photo_service: bool | None = field(default=None, metadata=field_options(alias="photoService"))
    pick_up_type: str | None = field(default=None, metadata=field_options(alias="pickUpType"))
    post_office: bool | None = field(default=None, metadata=field_options(alias="postOffice"))
    self_checkout: bool | None = field(default=None, metadata=field_options(alias="selfCheckout"))
    self_scan: bool | None = field(default=None, metadata=field_options(alias="selfScan"))
    wifi: bool | None = None


@dataclass(kw_only=True)
class StoreService(DataClassORJSONMixin):
    """Whether a store offers a service."""

    available: bool = False


@dataclass(kw_only=True)
class StoreCommerce(DataClassORJSONMixin):
    """Which ways of shopping a store offers."""

    in_store: StoreService | None = field(default=None, metadata=field_options(alias="inStore"))
    home_delivery: StoreService | None = field(default=None, metadata=field_options(alias="homeDelivery"))
    collection: StoreService | None = None

    @property
    def active(self) -> bool:
        """Return whether the store offers any way of shopping; Jumbo also lists old copies of stores that offer none."""
        return any(service is not None and service.available for service in (self.in_store, self.home_delivery, self.collection))


@dataclass(kw_only=True)
class StoreContact(DataClassORJSONMixin):
    """How to reach a store."""

    phone_number: str | None = field(default=None, metadata=field_options(alias="phoneNumber"))


@dataclass(kw_only=True)
class StoreDetail(DataClassORJSONMixin):
    """A Jumbo store or pick-up point with its opening hours."""

    store_id: str = field(metadata=field_options(alias="storeId"))
    complex_number: str | None = field(default=None, metadata=field_options(alias="complexNumber"))
    name: str | None = None
    website_url: str | None = field(default=None, metadata=field_options(alias="websiteURL"))
    distance: float | None = field(default=None, metadata=field_options(deserialize=float))
    opening_hours: OpeningHours | None = field(default=None, metadata=field_options(alias="openingHours"))
    location: StoreAddressLocation | None = None
    contact: StoreContact | None = None
    facilities: StoreFacilities | None = None
    commerce: StoreCommerce | None = None

    def for_date(self, day: date) -> StoreDay:
        """Return the opening hours on a date; closed when Jumbo has no opening hours for the store."""
        if self.opening_hours is None:
            return StoreDay(day=day, opens_at=None, closes_at=None)
        return self.opening_hours.for_date(day)


@dataclass(kw_only=True)
class StoreSearch(DataClassORJSONMixin):
    """One page of stores near a location, nearest first, with their distance in kilometres."""

    stores: list[StoreDetail] = field(default_factory=list)
    total_count: int | None = field(default=None, metadata=field_options(alias="totalCount"))
    total_pages: int | None = field(default=None, metadata=field_options(alias="totalPages"))
    page: int | None = None
