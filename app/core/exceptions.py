class EventNotFoundError(Exception):
    def __init__(self, event_id: int):
        self.event_id = event_id
        super().__init__(f"Event {event_id} not found")


class LockNotFoundError(Exception):
    def __init__(self, lock_id: str):
        self.lock_id = lock_id
        super().__init__(f"Lock {lock_id} not found")


class SeatLockConflictError(Exception):
    def __init__(self, lock_id: str):
        self.lock_id = lock_id
        super().__init__(
            f"Lock {lock_id} is currently being processed by another request"
        )


class InvalidTokenError(Exception):
    def __init__(self) -> None:
        super().__init__("Invalid token")


class TokenExpiredError(Exception):
    def __init__(self) -> None:
        super().__init__("Token expired")


class InvalidCredentialsError(Exception):
    def __init__(self) -> None:
        super().__init__("Invalid credentials")
