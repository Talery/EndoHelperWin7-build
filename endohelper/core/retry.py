from __future__ import annotations

import time
from typing import Callable, Optional, TypeVar

T = TypeVar("T")


def retry_call(
    operation: Callable[[], T],
    *,
    should_retry: Callable[[Exception], bool],
    retries: int = 1,
    delay_s: float = 0.0,
    on_retry: Optional[Callable[[int, Exception], None]] = None,
) -> T:
    """
    Execute operation with retry policy.

    retries=1 means one additional attempt after initial failure.
    """
    attempts_total = max(int(retries), 0) + 1
    attempt = 1
    while True:
        try:
            return operation()
        except Exception as exc:
            if attempt >= attempts_total or not should_retry(exc):
                raise
            if callable(on_retry):
                on_retry(attempt, exc)
            if delay_s > 0:
                time.sleep(delay_s)
            attempt += 1

