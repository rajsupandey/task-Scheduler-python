"""
Retry helper: retries a callable on exception with configurable backoff.
"""
import time
import logging
from functools import wraps
from typing import Callable, Tuple, Type

logger = logging.getLogger("scheduler")


def retry(max_retries: int = 0, delay: float = 5.0, backoff: float = 1.0,
          exceptions: Tuple[Type[BaseException], ...] = (Exception,)):
    """Decorator factory that retries the wrapped function on failure.

    Args:
        max_retries: number of retries AFTER the first attempt (0 = no retry).
        delay: seconds to wait before the first retry.
        backoff: multiplier applied to delay after each retry (1.0 = constant delay).
        exceptions: tuple of exception types that should trigger a retry.
    """
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            attempt = 0
            current_delay = delay
            while True:
                try:
                    return func(*args, **kwargs)
                except exceptions as exc:
                    attempt += 1
                    if attempt > max_retries:
                        logger.error(
                            "Function %s failed after %d attempt(s): %s",
                            getattr(func, "__name__", "task"), attempt, exc,
                        )
                        raise
                    logger.warning(
                        "Function %s failed (attempt %d/%d): %s. Retrying in %.1fs...",
                        getattr(func, "__name__", "task"), attempt, max_retries, exc, current_delay,
                    )
                    time.sleep(current_delay)
                    current_delay *= backoff
        return wrapper
    return decorator


def run_with_retry(func: Callable, max_retries: int = 0, delay: float = 5.0,
                    backoff: float = 1.0, exceptions: Tuple[Type[BaseException], ...] = (Exception,),
                    *args, **kwargs):
    """Functional (non-decorator) variant, useful when wrapping calls dynamically."""
    wrapped = retry(max_retries=max_retries, delay=delay, backoff=backoff, exceptions=exceptions)(func)
    return wrapped(*args, **kwargs)
