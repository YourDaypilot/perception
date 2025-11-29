"""
Trace Logger - File-based logging system for debugging
No console logs - all logs stored in trace/ directory for debugging
"""
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Optional
import json


class TraceLogger:
    """
    Centralized trace logging system that stores all runtime logs to files.
    Each module gets its own log file for easier debugging.
    """

    _instances = {}

    def __init__(self, module_name: str, log_level: int = logging.DEBUG):
        """
        Initialize a trace logger for a specific module.

        Args:
            module_name: Name of the module (e.g., 'imu_handler', 'stream_processor')
            log_level: Logging level (default: DEBUG)
        """
        self.module_name = module_name
        self.log_level = log_level

        # Create trace directory if it doesn't exist
        self.trace_dir = Path(__file__).parent.parent / "trace"
        self.trace_dir.mkdir(exist_ok=True)

        # Create log file with timestamp
        timestamp = datetime.now().strftime("%Y%m%d")
        self.log_file = self.trace_dir / f"{module_name}_{timestamp}.log"

        # Setup logger
        self.logger = logging.getLogger(module_name)
        self.logger.setLevel(log_level)

        # Remove any existing handlers to avoid duplicates
        self.logger.handlers.clear()

        # File handler - detailed logs
        file_handler = logging.FileHandler(self.log_file, mode='a', encoding='utf-8')
        file_handler.setLevel(log_level)

        # Detailed formatter with timestamp, level, and message
        formatter = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(name)s | %(funcName)s:%(lineno)d | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S.%f'
        )
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)

        # IMPORTANT: Prevent propagation to root logger (no console output)
        self.logger.propagate = False

        self.info(f"TraceLogger initialized for {module_name}")

    @classmethod
    def get_logger(cls, module_name: str, log_level: int = logging.DEBUG) -> 'TraceLogger':
        """
        Get or create a trace logger instance for a module.
        Ensures only one logger per module.

        Args:
            module_name: Name of the module
            log_level: Logging level

        Returns:
            TraceLogger instance
        """
        if module_name not in cls._instances:
            cls._instances[module_name] = cls(module_name, log_level)
        return cls._instances[module_name]

    def debug(self, message: str, **kwargs):
        """Log debug message with optional context data"""
        if kwargs:
            message = f"{message} | Context: {json.dumps(kwargs)}"
        self.logger.debug(message)

    def info(self, message: str, **kwargs):
        """Log info message with optional context data"""
        if kwargs:
            message = f"{message} | Context: {json.dumps(kwargs)}"
        self.logger.info(message)

    def warning(self, message: str, **kwargs):
        """Log warning message with optional context data"""
        if kwargs:
            message = f"{message} | Context: {json.dumps(kwargs)}"
        self.logger.warning(message)

    def error(self, message: str, error: Optional[Exception] = None, **kwargs):
        """Log error message with optional exception and context data"""
        if error:
            message = f"{message} | Error: {str(error)} | Type: {type(error).__name__}"
        if kwargs:
            message = f"{message} | Context: {json.dumps(kwargs)}"
        self.logger.error(message, exc_info=error is not None)

    def critical(self, message: str, error: Optional[Exception] = None, **kwargs):
        """Log critical message with optional exception and context data"""
        if error:
            message = f"{message} | Error: {str(error)} | Type: {type(error).__name__}"
        if kwargs:
            message = f"{message} | Context: {json.dumps(kwargs)}"
        self.logger.critical(message, exc_info=error is not None)

    def log_data(self, operation: str, data: dict, status: str = "success"):
        """
        Log structured data for debugging data flow.

        Args:
            operation: Name of the operation (e.g., 'sensor_read', 'feature_extract')
            data: Data to log
            status: Operation status (success/error/warning)
        """
        log_entry = {
            "operation": operation,
            "status": status,
            "timestamp": datetime.now().isoformat(),
            "data": data
        }
        self.info(f"DATA_LOG | {json.dumps(log_entry)}")

    def log_performance(self, operation: str, duration_ms: float, **metrics):
        """
        Log performance metrics for debugging bottlenecks.

        Args:
            operation: Name of the operation
            duration_ms: Duration in milliseconds
            **metrics: Additional performance metrics
        """
        perf_entry = {
            "operation": operation,
            "duration_ms": duration_ms,
            "metrics": metrics,
            "timestamp": datetime.now().isoformat()
        }
        self.info(f"PERF_LOG | {json.dumps(perf_entry)}")

    def log_state_change(self, component: str, old_state: str, new_state: str, reason: str = ""):
        """
        Log state transitions for debugging state machines.

        Args:
            component: Component name
            old_state: Previous state
            new_state: New state
            reason: Reason for state change
        """
        state_entry = {
            "component": component,
            "old_state": old_state,
            "new_state": new_state,
            "reason": reason,
            "timestamp": datetime.now().isoformat()
        }
        self.info(f"STATE_CHANGE | {json.dumps(state_entry)}")


# Convenience function to get logger
def get_trace_logger(module_name: str) -> TraceLogger:
    """
    Convenience function to get a trace logger.

    Args:
        module_name: Name of the module

    Returns:
        TraceLogger instance
    """
    return TraceLogger.get_logger(module_name)
