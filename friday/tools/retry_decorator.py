
import time
import functools
import logging
from smolagents import tool

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

@tool
def retry_with_backoff(max_retries=3, initial_delay=1, backoff_factor=2, catch_exceptions=(Exception,)):
    """
    A decorator that retries a function call with exponential backoff on specified exceptions.

    Args:
        max_retries (int): Maximum number of retries.
        initial_delay (int): Initial delay in seconds before the first retry.
        backoff_factor (int): Factor by which the delay increases (e.g., 2 for exponential).
        catch_exceptions (tuple): A tuple of exception types to catch and retry on.
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            delay = initial_delay
            for i in range(max_retries + 1): # max_retries attempts + 1 for the initial call
                try:
                    return func(*args, **kwargs)
                except catch_exceptions as e:
                    if i == max_retries:
                        logging.error(f"Function {func.__name__} failed after {max_retries} retries. Raising original exception.")
                        raise
                    logging.warning(f"Attempt {i+1}/{max_retries+1} failed for {func.__name__} with error: {e}. Retrying in {delay:.2f} seconds...")
                    time.sleep(delay)
                    delay *= backoff_factor
        return wrapper
    return decorator

