import time
from collections import OrderedDict

from fastapi import HTTPException, status


class AttemptLimiter:
    """Limits attempts per key within a fixed time window.

    Counts live in this process's memory: they reset on restart and are not
    shared between workers. Use a shared store such as Redis if the API ever
    runs as more than one process.
    """

    def __init__(self, max_attempts: int, window_seconds: int, max_keys: int = 10_000):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self.max_keys = max_keys
        self._windows: OrderedDict[str, tuple[float, int]] = OrderedDict()

    def record(self, key: str) -> None:
        """Count an attempt, raising 429 once the limit has been used up."""
        now = time.monotonic()
        started, count = self._windows.get(key, (now, 0))

        if now - started >= self.window_seconds:
            self._windows.pop(key, None)
            started, count = now, 0

        if count >= self.max_attempts:
            retry_after = int(self.window_seconds - (now - started)) + 1
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many login attempts. Please try again later.",
                headers={"Retry-After": str(retry_after)},
            )

        self._windows[key] = (started, count + 1)

        while len(self._windows) > self.max_keys:
            self._windows.popitem(last=False)

    def reset(self, key: str) -> None:
        self._windows.pop(key, None)


login_limiter = AttemptLimiter(max_attempts=10, window_seconds=15 * 60)
