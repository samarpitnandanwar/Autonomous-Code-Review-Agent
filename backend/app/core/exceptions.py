"""Typed application exceptions."""


class AppError(Exception):
    def __init__(self, message: str, *, code: str = "app_error") -> None:
        self.message = message
        self.code = code
        super().__init__(message)


class AuthenticationError(AppError):
    def __init__(self, message: str = "Email or password is incorrect.") -> None:
        super().__init__(message, code="authentication_failed")


class AuthorizationError(AppError):
    def __init__(self, message: str = "Not authenticated.") -> None:
        super().__init__(message, code="unauthorized")


class ConflictError(AppError):
    def __init__(self, message: str, *, code: str = "conflict") -> None:
        super().__init__(message, code=code)


class ValidationAppError(AppError):
    def __init__(self, message: str) -> None:
        super().__init__(message, code="validation_error")


class NotFoundError(AppError):
    def __init__(self, message: str = "Resource not found.") -> None:
        super().__init__(message, code="not_found")
