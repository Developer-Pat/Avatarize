"""
Logging configuration for avatarize.

This module provides centralized logging configuration
for the entire avatarize package.
"""

import logging
import logging.config
import sys
from pathlib import Path
from typing import Optional, Dict, Any


class LoggingConfig:
    """
    Centralized logging configuration for avatarize.
    
    This class provides methods to configure logging
    with different levels and output destinations.
    """
    
    @staticmethod
    def setup_logging(
        level: str = "INFO",
        log_file: Optional[str] = None,
        console_output: bool = True,
        format_string: Optional[str] = None
    ):
        """
        Set up logging configuration.
        
        Args:
            level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            log_file: Path to log file (optional)
            console_output: Whether to output to console
            format_string: Custom log format string
        """
        if format_string is None:
            format_string = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        
        handlers = {}
        
        if console_output:
            handlers['console'] = {
                'class': 'logging.StreamHandler',
                'stream': sys.stdout,
                'formatter': 'standard',
                'level': level
            }
        
        if log_file:
            # Ensure log directory exists
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            
            handlers['file'] = {
                'class': 'logging.FileHandler',
                'filename': log_file,
                'formatter': 'standard',
                'level': level
            }
        
        config = {
            'version': 1,
            'disable_existing_loggers': False,
            'formatters': {
                'standard': {
                    'format': format_string
                },
                'detailed': {
                    'format': '%(asctime)s - %(name)s - %(levelname)s - %(pathname)s:%(lineno)d - %(message)s'
                }
            },
            'handlers': handlers,
            'loggers': {
                'avatarize': {
                    'handlers': list(handlers.keys()),
                    'level': level,
                    'propagate': False
                },
                '__main__': {
                    'handlers': list(handlers.keys()),
                    'level': level,
                    'propagate': False
                }
            },
            'root': {
                'handlers': list(handlers.keys()),
                'level': level
            }
        }
        
        logging.config.dictConfig(config)
    
    @staticmethod
    def get_logger(name: str) -> logging.Logger:
        """
        Get a logger instance with the specified name.
        
        Args:
            name: Logger name
            
        Returns:
            Configured logger instance
        """
        return logging.getLogger(name)
    
    @staticmethod
    def setup_error_handler(logger: logging.Logger):
        """
        Set up global exception handler.
        
        Args:
            logger: Logger instance for error logging
        """
        def handle_exception(exc_type, exc_value, exc_traceback):
            if issubclass(exc_type, KeyboardInterrupt):
                # Don't log keyboard interrupts
                sys.__excepthook__(exc_type, exc_value, exc_traceback)
                return
            
            logger.critical(
                "Uncaught exception",
                exc_info=(exc_type, exc_value, exc_traceback)
            )
        
        sys.excepthook = handle_exception


class ErrorHandler:
    """
    Error handling utilities for avatarize operations.
    
    This class provides decorators and context managers
    for consistent error handling across the codebase.
    """
    
    @staticmethod
    def handle_operation(operation_name: str, logger: logging.Logger):
        """
        Decorator for handling operations with consistent error handling.
        
        Args:
            operation_name: Name of the operation for logging
            logger: Logger instance
            
        Returns:
            Decorator function
        """
        def decorator(func):
            def wrapper(*args, **kwargs):
                try:
                    logger.info(f"Starting {operation_name}")
                    result = func(*args, **kwargs)
                    logger.info(f"Completed {operation_name} successfully")
                    return result
                except Exception as e:
                    logger.error(f"Failed {operation_name}: {str(e)}", exc_info=True)
                    raise
            
            return wrapper
        return decorator
    
    @staticmethod
    def log_errors(logger: logging.Logger):
        """
        Context manager for logging errors in code blocks.
        
        Args:
            logger: Logger instance
            
        Returns:
            Context manager
        """
        class ErrorLoggingContext:
            def __init__(self, operation_name: str):
                self.operation_name = operation_name
                self.logger = logger
            
            def __enter__(self):
                self.logger.info(f"Starting {self.operation_name}")
                return self
            
            def __exit__(self, exc_type, exc_val, exc_tb):
                if exc_type is not None:
                    self.logger.error(
                        f"Failed {self.operation_name}: {str(exc_val)}",
                        exc_info=(exc_type, exc_val, exc_tb)
                    )
                    # Don't suppress the exception
                    return False
                else:
                    self.logger.info(f"Completed {self.operation_name} successfully")
                    return True
        
        return ErrorLoggingContext


class PerformanceLogger:
    """
    Performance logging utilities.
    
    This class provides tools for logging performance metrics
    and monitoring operation durations.
    """
    
    def __init__(self, logger: logging.Logger):
        """
        Initialize performance logger.
        
        Args:
            logger: Logger instance
        """
        self.logger = logger
        self.timers = {}
    
    def start_timer(self, operation_name: str):
        """
        Start timing an operation.
        
        Args:
            operation_name: Name of the operation being timed
        """
        import time
        self.timers[operation_name] = time.time()
        self.logger.debug(f"Started timer for {operation_name}")
    
    def stop_timer(self, operation_name: str) -> float:
        """
        Stop timing an operation and log the duration.
        
        Args:
            operation_name: Name of the operation being timed
            
        Returns:
            Duration in seconds
            
        Raises:
            KeyError: If timer for operation_name was not started
        """
        import time
        if operation_name not in self.timers:
            raise KeyError(f"No timer started for {operation_name}")
        
        duration = time.time() - self.timers[operation_name]
        self.logger.info(f"Operation {operation_name} completed in {duration:.2f} seconds")
        
        # Remove the timer
        del self.timers[operation_name]
        
        return duration
    
    def log_memory_usage(self, operation_name: str):
        """
        Log memory usage for an operation.
        
        Args:
            operation_name: Name of the operation
        """
        try:
            import psutil
            import os
            process = psutil.Process(os.getpid())
            memory_info = process.memory_info()
            memory_mb = memory_info.rss / 1024 / 1024
            self.logger.debug(f"Memory usage for {operation_name}: {memory_mb:.2f} MB")
        except ImportError:
            # psutil not available, skip memory logging
            pass


# Default logging setup
def setup_default_logging():
    """
    Set up default logging configuration.
    
    This function sets up a basic logging configuration
    that can be used throughout the application.
    """
    LoggingConfig.setup_logging(
        level="INFO",
        console_output=True
    )
    
    # Set up global exception handler
    logger = LoggingConfig.get_logger("avatarize")
    LoggingConfig.setup_error_handler(logger)
    
    return logger


# Create default logger instance
logger = setup_default_logging()