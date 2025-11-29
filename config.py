"""
Configuration for DayPilot Perception Core
"""
import os
from pathlib import Path


class Config:
    """Configuration class for DayPilot Perception Core"""

    # Base directory
    BASE_DIR = Path(__file__).parent

    # Trace logging
    TRACE_DIR = BASE_DIR / "trace"
    LOG_LEVEL = os.getenv("LOG_LEVEL", "DEBUG")

    # Sensor configuration
    IMU_SAMPLING_RATE = float(os.getenv("IMU_SAMPLING_RATE", "50.0"))  # Hz
    BIOMETRIC_SAMPLING_RATE = float(os.getenv("BIOMETRIC_SAMPLING_RATE", "1.0"))  # Hz
    ENVIRONMENT_SAMPLING_RATE = float(os.getenv("ENVIRONMENT_SAMPLING_RATE", "0.1"))  # Hz

    # Pipeline configuration
    FEATURE_OUTPUT_INTERVAL = float(os.getenv("FEATURE_OUTPUT_INTERVAL", "900.0"))  # 15 minutes
    STREAM_BUFFER_SIZE = int(os.getenv("STREAM_BUFFER_SIZE", "1000"))

    # InfluxDB configuration
    INFLUXDB_URL = os.getenv("INFLUXDB_URL", "http://localhost:8086")
    INFLUXDB_TOKEN = os.getenv("INFLUXDB_TOKEN", "your-token")
    INFLUXDB_ORG = os.getenv("INFLUXDB_ORG", "daypilot")
    INFLUXDB_BUCKET = os.getenv("INFLUXDB_BUCKET", "perception_data")

    # Redis configuration
    REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_DB = int(os.getenv("REDIS_DB", "0"))
    REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", None)

    # User configuration
    DEFAULT_USER_ID = os.getenv("DEFAULT_USER_ID", "user_123")

    @classmethod
    def get_summary(cls) -> dict:
        """Get configuration summary"""
        return {
            "trace_dir": str(cls.TRACE_DIR),
            "log_level": cls.LOG_LEVEL,
            "imu_sampling_rate": cls.IMU_SAMPLING_RATE,
            "biometric_sampling_rate": cls.BIOMETRIC_SAMPLING_RATE,
            "environment_sampling_rate": cls.ENVIRONMENT_SAMPLING_RATE,
            "feature_output_interval": cls.FEATURE_OUTPUT_INTERVAL,
            "influxdb_url": cls.INFLUXDB_URL,
            "redis_host": cls.REDIS_HOST,
            "redis_port": cls.REDIS_PORT,
        }


# Create trace directory if it doesn't exist
Config.TRACE_DIR.mkdir(exist_ok=True)
