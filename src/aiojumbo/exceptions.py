"""Asynchronous Python client for Jumbo."""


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
