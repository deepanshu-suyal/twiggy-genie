
from contextvars import ContextVar

# Each async request gets its own token context.
user_access_token: ContextVar[str | None] = ContextVar(
    "user_access_token",
    default=None
)
