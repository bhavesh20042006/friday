
import time
import functools
from smolagents import tool

def retry(max_retries=3, initial_delay=1, backoff_factor=2, catch_exceptions=(Exception,)):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            delay = initial_delay
            for i in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except catch_exceptions as e:
                    print(f"Attempt {i + 1} failed: {e}. Retrying in {delay} seconds...")
                    time.sleep(delay)
                    delay *= backoff_factor
            raise
        return wrapper
    return decorator

@tool
def example_retriable_function():
    """An example function to demonstrate the retry decorator."""
    return "This is a placeholder for a retriable function."

