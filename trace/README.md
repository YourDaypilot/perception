# Trace Logging Directory

This directory contains all runtime trace logs for debugging the DayPilot Perception Core system.

## Purpose

All system logs are stored here in separate files for each module. **No console logging is used** - all debugging information must be captured in these trace files.

## Log Files

Each module creates its own log file with the naming pattern: `{module_name}_{YYYYMMDD}.log`

Example log files:
- `imu_handler_20240115.log` - IMU sensor data collection logs
- `biometric_processor_20240115.log` - Biometric sensor processing logs
- `environment_monitor_20240115.log` - Environment monitoring logs
- `stream_processor_20240115.log` - Data stream processing logs
- `feature_extractor_20240115.log` - Feature extraction logs
- `sync_engine_20240115.log` - Data synchronization logs
- `influxdb_client_20240115.log` - InfluxDB storage logs
- `redis_cache_20240115.log` - Redis caching logs

## Log Format

Each log entry contains:
- **Timestamp**: Precise timestamp with microseconds
- **Level**: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
- **Module**: Module name
- **Function**: Function name and line number
- **Message**: Log message with optional context data

Example log entry:
```
2024-01-15 14:30:25.123456 | INFO     | imu_handler | start_collection:45 | IMU collection started
2024-01-15 14:30:25.234567 | DEBUG    | imu_handler | _process_reading:78 | Motion magnitude calculated | Context: {"magnitude": 1.23, "sample_count": 50}
```

## Special Log Types

### Data Logs
Logs marked with `DATA_LOG` contain structured data for debugging data flow:
```
2024-01-15 14:30:25.345678 | INFO     | stream_processor | log_data:156 | DATA_LOG | {"operation": "stream_output", "status": "success", "data": {...}}
```

### Performance Logs
Logs marked with `PERF_LOG` contain performance metrics:
```
2024-01-15 14:30:25.456789 | INFO     | feature_extractor | log_performance:189 | PERF_LOG | {"operation": "hrv_calculation", "duration_ms": 12.5}
```

### State Change Logs
Logs marked with `STATE_CHANGE` track state transitions:
```
2024-01-15 14:30:25.567890 | INFO     | environment_monitor | log_state_change:234 | STATE_CHANGE | {"component": "light_phase", "old_state": "darkness", "new_state": "dim", "reason": "light_intensity=45.0"}
```

## Debugging Workflow

When debugging an issue:

1. **Identify the relevant module** based on the issue description
2. **Open the corresponding log file** for that module
3. **Search for error markers**: Look for `ERROR` or `CRITICAL` level logs
4. **Examine context**: Check the `DATA_LOG` entries to see what data was being processed
5. **Check state transitions**: Look for `STATE_CHANGE` entries to understand system state
6. **Analyze performance**: Review `PERF_LOG` entries to identify bottlenecks
7. **Trace the flow**: Follow timestamps to understand the sequence of events

## Log Retention

- Log files are created daily with the date in the filename
- Old log files should be archived or deleted based on your retention policy
- The `.gitkeep` file ensures this directory exists in version control
- Actual `.log` files are excluded from git (see `.gitignore`)

## Usage in Code

Never use `print()` or `console.log()` for debugging. Always use the TraceLogger:

```python
from utils.trace_logger import get_trace_logger

logger = get_trace_logger("my_module")

# Basic logging
logger.info("Operation started")
logger.debug("Processing data", data_size=100)
logger.error("Operation failed", error=exception_obj)

# Data logging
logger.log_data("sensor_read", {"value": 123, "quality": 0.95})

# Performance logging
logger.log_performance("calculation", duration_ms=15.5, items_processed=1000)

# State change logging
logger.log_state_change("sensor", "idle", "collecting", reason="user_request")
```

## Notes

- All logs are written asynchronously to avoid blocking the main processing
- Each module gets its own logger instance (singleton pattern)
- Logs are automatically flushed to ensure data is not lost on crashes
- All timestamps are in local system time
