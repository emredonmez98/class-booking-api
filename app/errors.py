"""Expected failures, whose message is safe to show the client.

Raise one of these from any layer. The handler in app/main.py turns it into a JSON response
with the class's status code. Any other exception is treated as a bug: the client gets a
generic 500 and the details go to the log.
"""


class AppError(Exception):
    status_code = 400

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        # Stable and machine-readable, e.g. CLASS_FULL, so clients can switch on it.
        self.code = code
        self.message = message


class UnauthorizedError(AppError):
    status_code = 401


class PaymentRequiredError(AppError):
    status_code = 402


class ForbiddenError(AppError):
    status_code = 403


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    """The request is valid but clashes with the current state, e.g. the class is full."""

    status_code = 409
