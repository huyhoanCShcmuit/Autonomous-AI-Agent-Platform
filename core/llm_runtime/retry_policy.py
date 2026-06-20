import time


def retry_with_backoff(fn, max_retries=5, base_delay=4.0):
    last_error = None
    for attempt in range(max_retries):
        try:
            return fn()
        except Exception as exc:
            last_error = exc
            if attempt < max_retries - 1:
                time.sleep(base_delay * (2 ** attempt))
            else:
                raise last_error
