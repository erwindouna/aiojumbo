"""Models for the Jumbo login."""

from dataclasses import dataclass

from mashumaro.mixins.orjson import DataClassORJSONMixin


@dataclass(kw_only=True)
class Tokens(DataClassORJSONMixin):
    """Tokens of a Jumbo login.

    Store these after every change: Jumbo replaces the refresh token on each refresh.
    """

    access_token: str
    refresh_token: str
    expires_at: float
    customer_id: str | None = None


@dataclass(kw_only=True)
class AuthorizationRequest:
    """A login the user has to complete in a browser."""

    url: str
    state: str
    code_verifier: str
