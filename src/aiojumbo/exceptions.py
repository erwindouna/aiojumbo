"""Asynchronous Python client for Jumbo."""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from aiojumbo.models.common import Money


class JumboError(Exception):
    """Generic exception for Jumbo errors."""


class JumboConnectionError(JumboError):
    """Exception raised for connection errors."""


class JumboTimeoutError(JumboConnectionError):
    """Exception raised for timeout errors."""


class JumboAuthenticationError(JumboError):
    """Exception raised when the login or the session is no longer valid; log in again."""


class JumboResponseError(JumboError):
    """Exception raised when the API answers with something unexpected."""

    def __init__(self, message: str, *, errors: list[dict[str, Any]] | None = None) -> None:
        """Initialize the error.

        Args:
        ----
            message: What went wrong.
            errors: The GraphQL errors of the answer, if it had any.

        """
        super().__init__(message)
        self.errors = errors or []


class JumboBasketError(JumboError):
    """Exception raised when Jumbo rejects a basket operation."""

    def __init__(self, reason: str | None, message: str | None) -> None:
        """Initialize the error.

        Args:
        ----
            reason: Reason code from Jumbo, for example 'INVALID_INPUT'.
            message: Message from Jumbo.

        """
        super().__init__(f"{reason}: {message}")
        self.reason = reason
        self.message = message


class JumboCheckoutError(JumboError):
    """Exception raised when Jumbo rejects a step of the checkout or a change of an order."""

    def __init__(
        self,
        reason: str | None,
        message: str | None,
        *,
        spend_limit: Money | None = None,
        exceeded_amount: Money | None = None,
    ) -> None:
        """Initialize the error.

        Args:
        ----
            reason: Reason code, for example 'ORDER_PAST_CUTOFF'; see `CheckoutErrorReason`.
            message: Message from Jumbo.
            spend_limit: Spend limit of a business account, when that is what was exceeded.
            exceeded_amount: Amount over the spend limit.

        """
        super().__init__(f"{reason}: {message}")
        self.reason = reason
        self.message = message
        self.spend_limit = spend_limit
        self.exceeded_amount = exceeded_amount
