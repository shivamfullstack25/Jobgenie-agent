"""
Retry Utility for JobGenie Backend.

Provides robust retry mechanisms for external API calls, database operations,
and any potentially flaky operations with exponential backoff, jitter, and
circuit breaker patterns for production-grade reliability.
"""

import asyncio
import logging
import random
import time
from datetime import datetime, timedelta
from typing import Any, Callable, Optional, Union, List, Dict
from functools import wraps
from enum import Enum

logger = logging.getLogger("jobgenie.retry")

class RetryError(Exception):
    """Custom exception for retry failures."""
    
    def __init__(self, message: str, attempts: int, last_exception: Exception):
        self.message = message
        self.attempts = attempts
        self.last_exception = last_exception
        super().__init__(f"{message} (failed after {attempts} attempts): {last_exception}")

class CircuitState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"      # Normal operation
    OPEN = "open"         # Failing, rejecting calls
    HALF_OPEN = "half_open"  # Testing if service recovered

class CircuitBreaker:
    """Circuit breaker implementation for preventing cascading failures."""
    
    def __init__(
        self,
        failure_threshold: int = 5,
        timeout: int = 60,
        expected_exception: type = Exception
    ):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.expected_exception = expected_exception
        self.failure_count = 0
        self.last_failure_time = None
        self.state = CircuitState.CLOSED
        
    def call(self, func: Callable, *args, **kwargs):
        """Execute function with circuit breaker protection."""
        if self.state == CircuitState.OPEN:
            if self._should_attempt_reset():
                self.state = CircuitState.HALF_OPEN
            else:
                raise RetryError(
                    "Circuit breaker is OPEN",
                    0,
                    Exception("Service temporarily unavailable")
                )
        
        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except self.expected_exception as e:
            self._on_failure()
            raise e
    
    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt reset."""
        return (
            self.last_failure_time is not None and
            time.time() - self.last_failure_time >= self.timeout
        )
    
    def _on_success(self):
        """Handle successful call."""
        self.failure_count = 0
        self.state = CircuitState.CLOSED
    
    def _on_failure(self):
        """Handle failed call."""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitState.OPEN

# Global circuit breakers for different services
_circuit_breakers: Dict[str, CircuitBreaker] = {}

def get_circuit_breaker(name: str, **kwargs) -> CircuitBreaker:
    """Get or create a circuit breaker for a service."""
    if name not in _circuit_breakers:
        _circuit_breakers[name] = CircuitBreaker(**kwargs)
    return _circuit_breakers[name]

async def retry_async(
    func: Callable,
    *args,
    retries: int = 3,
    delay: Union[int, float] = 1.0,
    exponential_backoff: bool = True,
    jitter: bool = True,
    max_delay: Union[int, float] = 60.0,
    exceptions: tuple = (Exception,),
    circuit_breaker: Optional[str] = None,
    timeout: Optional[float] = None,
    **kwargs
) -> Any:
    """
    Async retry decorator with exponential backoff and jitter.
    
    Args:
        func: Async function to retry
        retries: Maximum number of retry attempts
        delay: Initial delay between retries in seconds
        exponential_backoff: Use exponential backoff strategy
        jitter: Add random jitter to prevent thundering herd
        max_delay: Maximum delay between retries
        exceptions: Tuple of exceptions that trigger retry
        circuit_breaker: Name of circuit breaker to use
        timeout: Timeout for individual function calls
        *args, **kwargs: Arguments passed to the function
        
    Returns:
        Result of the function call
        
    Raises:
        RetryError: If all retry attempts fail
    """
    if retries < 0:
        retries = 0
    
    # Get circuit breaker if specified
    breaker = get_circuit_breaker(circuit_breaker) if circuit_breaker else None
    
    last_exception = None
    
    for attempt in range(retries + 1):
        try:
            # Log attempt
            if attempt > 0:
                logger.info(
                    f"Retry attempt {attempt}/{retries} for {func.__name__}",
                    extra={
                        "function": func.__name__,
                        "attempt": attempt,
                        "max_retries": retries,
                        "args": str(args)[:100],  # Truncate long args
                    }
                )
            
            # Apply circuit breaker if configured
            if breaker:
                if asyncio.iscoroutinefunction(func):
                    async def wrapped_func():
                        return await func(*args, **kwargs)
                    result = breaker.call(wrapped_func)
                    if asyncio.iscoroutine(result):
                        result = await result
                else:
                    result = breaker.call(func, *args, **kwargs)
            else:
                # Apply timeout if specified
                if timeout and asyncio.iscoroutinefunction(func):
                    result = await asyncio.wait_for(func(*args, **kwargs), timeout=timeout)
                elif asyncio.iscoroutinefunction(func):
                    result = await func(*args, **kwargs)
                else:
                    result = func(*args, **kwargs)
            
            # Success - log and return
            if attempt > 0:
                logger.info(
                    f"Retry succeeded for {func.__name__} after {attempt} attempts",
                    extra={
                        "function": func.__name__,
                        "successful_attempt": attempt,
                        "total_attempts": attempt + 1
                    }
                )
            
            return result
            
        except exceptions as e:
            last_exception = e
            
            # Log the failure
            logger.warning(
                f"Attempt {attempt + 1}/{retries + 1} failed for {func.__name__}: {e}",
                extra={
                    "function": func.__name__,
                    "attempt": attempt + 1,
                    "max_attempts": retries + 1,
                    "exception_type": type(e).__name__,
                    "exception_message": str(e)
                },
                exc_info=attempt == retries  # Full traceback on final failure
            )
            
            # If this was the last attempt, break
            if attempt == retries:
                break
            
            # Calculate delay for next attempt
            current_delay = delay
            if exponential_backoff:
                current_delay = delay * (2 ** attempt)
            
            # Add jitter to prevent thundering herd
            if jitter:
                current_delay *= (0.5 + random.random() * 0.5)
            
            # Respect max delay
            current_delay = min(current_delay, max_delay)
            
            logger.debug(
                f"Waiting {current_delay:.2f}s before retry {attempt + 2}",
                extra={
                    "function": func.__name__,
                    "delay": current_delay,
                    "next_attempt": attempt + 2
                }
            )
            
            await asyncio.sleep(current_delay)
        
        except Exception as e:
            # Unexpected exception that shouldn't trigger retry
            logger.error(
                f"Unexpected exception in {func.__name__}: {e}",
                extra={
                    "function": func.__name__,
                    "attempt": attempt + 1,
                    "exception_type": type(e).__name__,
                    "unexpected": True
                },
                exc_info=True
            )
            raise e
    
    # All retries exhausted
    error_msg = f"Function {func.__name__} failed after {retries + 1} attempts"
    logger.error(
        error_msg,
        extra={
            "function": func.__name__,
            "total_attempts": retries + 1,
            "final_exception": str(last_exception)
        }
    )
    
    raise RetryError(error_msg, retries + 1, last_exception)

def retry_sync(
    retries: int = 3,
    delay: Union[int, float] = 1.0,
    exponential_backoff: bool = True,
    jitter: bool = True,
    max_delay: Union[int, float] = 60.0,
    exceptions: tuple = (Exception,),
    circuit_breaker: Optional[str] = None
):
    """
    Synchronous retry decorator.
    
    Usage:
        @retry_sync(retries=3, delay=2)
        def flaky_function():
            # Your code here
            pass
    """
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            return asyncio.run(
                retry_async(
                    func, *args,
                    retries=retries,
                    delay=delay,
                    exponential_backoff=exponential_backoff,
                    jitter=jitter,
                    max_delay=max_delay,
                    exceptions=exceptions,
                    circuit_breaker=circuit_breaker,
                    **kwargs
                )
            )
        return wrapper
    return decorator

def retry_decorator(
    retries: int = 3,
    delay: Union[int, float] = 1.0,
    exponential_backoff: bool = True,
    jitter: bool = True,
    max_delay: Union[int, float] = 60.0,
    exceptions: tuple = (Exception,),
    circuit_breaker: Optional[str] = None,
    timeout: Optional[float] = None
):
    """
    Async retry decorator.
    
    Usage:
        @retry_decorator(retries=3, delay=2, exceptions=(ConnectionError, TimeoutError))
        async def flaky_async_function():
            # Your code here
            pass
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            return await retry_async(
                func, *args,
                retries=retries,
                delay=delay,
                exponential_backoff=exponential_backoff,
                jitter=jitter,
                max_delay=max_delay,
                exceptions=exceptions,
                circuit_breaker=circuit_breaker,
                timeout=timeout,
                **kwargs
            )
        return wrapper
    return decorator

# Convenience functions for common retry patterns

async def retry_database_operation(func: Callable, *args, **kwargs) -> Any:
    """Retry database operations with appropriate settings."""
    from sqlalchemy.exc import DisconnectionError, TimeoutError, OperationalError
    
    return await retry_async(
        func, *args,
        retries=3,
        delay=0.5,
        exponential_backoff=True,
        jitter=True,
        max_delay=5.0,
        exceptions=(DisconnectionError, TimeoutError, OperationalError),
        circuit_breaker="database",
        **kwargs
    )

async def retry_http_request(func: Callable, *args, **kwargs) -> Any:
    """Retry HTTP requests with appropriate settings."""
    import aiohttp
    
    return await retry_async(
        func, *args,
        retries=3,
        delay=1.0,
        exponential_backoff=True,
        jitter=True,
        max_delay=30.0,
        exceptions=(
            aiohttp.ClientError,
            aiohttp.ServerTimeoutError,
            ConnectionError,
            TimeoutError
        ),
        circuit_breaker="http",
        timeout=30.0,
        **kwargs
    )

async def retry_llm_request(func: Callable, *args, **kwargs) -> Any:
    """Retry LLM API calls with appropriate settings."""
    return await retry_async(
        func, *args,
        retries=5,  # LLMs can be flaky
        delay=2.0,
        exponential_backoff=True,
        jitter=True,
        max_delay=60.0,
        exceptions=(
            ConnectionError,
            TimeoutError,
            Exception  # LLM APIs can throw various exceptions
        ),
        circuit_breaker="llm",
        timeout=120.0,  # LLMs can be slow
        **kwargs
    )

async def retry_playwright_operation(func: Callable, *args, **kwargs) -> Any:
    """Retry Playwright operations with appropriate settings."""
    return await retry_async(
        func, *args,
        retries=3,
        delay=3.0,  # Browser operations need more time
        exponential_backoff=True,
        jitter=True,
        max_delay=30.0,
        exceptions=(
            Exception,  # Playwright can throw various exceptions
        ),
        circuit_breaker="playwright",
        timeout=60.0,
        **kwargs
    )

# Health monitoring for retry system
class RetryMetrics:
    """Collect metrics about retry operations."""
    
    def __init__(self):
        self.metrics = {
            "total_calls": 0,
            "total_retries": 0,
            "total_failures": 0,
            "circuit_breaker_trips": 0,
            "functions": {}
        }
    
    def record_call(self, function_name: str, attempts: int, success: bool):
        """Record metrics for a retry operation."""
        self.metrics["total_calls"] += 1
        self.metrics["total_retries"] += attempts - 1
        
        if not success:
            self.metrics["total_failures"] += 1
        
        if function_name not in self.metrics["functions"]:
            self.metrics["functions"][function_name] = {
                "calls": 0,
                "retries": 0,
                "failures": 0,
                "avg_attempts": 0.0
            }
        
        func_metrics = self.metrics["functions"][function_name]
        func_metrics["calls"] += 1
        func_metrics["retries"] += attempts - 1
        if not success:
            func_metrics["failures"] += 1
        
        # Update average attempts
        func_metrics["avg_attempts"] = (
            func_metrics["retries"] + func_metrics["calls"]
        ) / func_metrics["calls"]
    
    def get_metrics(self) -> dict:
        """Get current metrics."""
        return self.metrics.copy()
    
    def reset_metrics(self):
        """Reset all metrics."""
        self.__init__()

# Global metrics instance
retry_metrics = RetryMetrics()

def get_retry_health() -> dict:
    """Get health information about the retry system."""
    metrics = retry_metrics.get_metrics()
    
    # Calculate health score
    total_calls = metrics["total_calls"]
    total_failures = metrics["total_failures"]
    
    if total_calls == 0:
        success_rate = 1.0
    else:
        success_rate = (total_calls - total_failures) / total_calls
    
    # Get circuit breaker states
    breaker_states = {
        name: breaker.state.value 
        for name, breaker in _circuit_breakers.items()
    }
    
    return {
        "success_rate": success_rate,
        "total_calls": total_calls,
        "total_retries": metrics["total_retries"],
        "total_failures": total_failures,
        "circuit_breakers": breaker_states,
        "metrics": metrics,
        "healthy": success_rate > 0.95 and all(
            state != CircuitState.OPEN.value 
            for state in breaker_states.values()
        )
    }

# Export main functions
__all__ = [
    "retry_async",
    "retry_sync", 
    "retry_decorator",
    "retry_database_operation",
    "retry_http_request",
    "retry_llm_request",
    "retry_playwright_operation",
    "RetryError",
    "CircuitBreaker",
    "get_circuit_breaker",
    "get_retry_health",
    "retry_metrics"
] 