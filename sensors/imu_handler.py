"""
IMU Handler - Accelerometer and Gyroscope Data Collection
Detects motion patterns and circadian activity rhythms
"""
import asyncio
import time
from datetime import datetime
from typing import Dict, Optional, Tuple
import numpy as np
from dataclasses import dataclass

from utils.trace_logger import get_trace_logger


@dataclass
class IMUReading:
    """IMU sensor reading data structure"""
    timestamp: float
    accel_x: float
    accel_y: float
    accel_z: float
    gyro_x: float
    gyro_y: float
    gyro_z: float


class IMUHandler:
    """
    Handles IMU (Inertial Measurement Unit) data collection and processing.
    Recognizes motion patterns: sedentary, walking, vigorous activity.
    Detects circadian activity rhythms.
    """

    # Motion pattern thresholds (m/s^2)
    SEDENTARY_THRESHOLD = 0.5
    WALKING_THRESHOLD = 2.0
    VIGOROUS_THRESHOLD = 5.0

    def __init__(self, sampling_rate: float = 50.0):
        """
        Initialize IMU Handler.

        Args:
            sampling_rate: Sampling frequency in Hz (default: 50Hz)
        """
        self.logger = get_trace_logger("imu_handler")
        self.sampling_rate = sampling_rate
        self.sampling_interval = 1.0 / sampling_rate

        # Data buffers
        self.reading_buffer = []
        self.buffer_size = int(sampling_rate * 60)  # 1 minute buffer

        # State tracking
        self.is_collecting = False
        self.current_pattern = "unknown"
        self.total_readings = 0

        self.logger.info(
            "IMU Handler initialized",
            sampling_rate=sampling_rate,
            buffer_size=self.buffer_size
        )

    async def start_collection(self):
        """Start IMU data collection"""
        if self.is_collecting:
            self.logger.warning("IMU collection already running")
            return

        self.logger.log_state_change(
            "imu_handler",
            old_state="stopped",
            new_state="collecting",
            reason="start_collection called"
        )

        self.is_collecting = True
        self.logger.info("IMU collection started")

        try:
            while self.is_collecting:
                reading = await self._read_sensor()
                self._process_reading(reading)
                await asyncio.sleep(self.sampling_interval)
        except Exception as e:
            self.logger.error("Error in IMU collection loop", error=e)
            self.is_collecting = False
            raise

    async def stop_collection(self):
        """Stop IMU data collection"""
        self.logger.log_state_change(
            "imu_handler",
            old_state="collecting",
            new_state="stopped",
            reason="stop_collection called"
        )

        self.is_collecting = False
        self.logger.info("IMU collection stopped", total_readings=self.total_readings)

    async def _read_sensor(self) -> IMUReading:
        """
        Read data from IMU sensor.
        In production, this would interface with actual hardware.
        For now, simulates sensor readings.

        Returns:
            IMUReading object
        """
        start_time = time.time()

        # Simulate sensor read (in production, replace with actual sensor API)
        # Simulating realistic human motion patterns
        timestamp = time.time()

        # Base acceleration (gravity + small movements)
        accel_x = np.random.normal(0, 0.3)
        accel_y = np.random.normal(0, 0.3)
        accel_z = np.random.normal(9.81, 0.2)  # Gravity component

        # Gyroscope (rotational velocity)
        gyro_x = np.random.normal(0, 0.1)
        gyro_y = np.random.normal(0, 0.1)
        gyro_z = np.random.normal(0, 0.1)

        reading = IMUReading(
            timestamp=timestamp,
            accel_x=accel_x,
            accel_y=accel_y,
            accel_z=accel_z,
            gyro_x=gyro_x,
            gyro_y=gyro_y,
            gyro_z=gyro_z
        )

        duration = (time.time() - start_time) * 1000
        self.logger.log_performance("sensor_read", duration, sensor="imu")

        return reading

    def _process_reading(self, reading: IMUReading):
        """
        Process IMU reading and update buffers.

        Args:
            reading: IMU reading to process
        """
        self.reading_buffer.append(reading)
        self.total_readings += 1

        # Maintain buffer size
        if len(self.reading_buffer) > self.buffer_size:
            self.reading_buffer.pop(0)

        # Log data periodically (every 100 readings)
        if self.total_readings % 100 == 0:
            self.logger.log_data(
                "imu_reading",
                {
                    "timestamp": reading.timestamp,
                    "accel": [reading.accel_x, reading.accel_y, reading.accel_z],
                    "gyro": [reading.gyro_x, reading.gyro_y, reading.gyro_z],
                    "buffer_size": len(self.reading_buffer)
                }
            )

    def calculate_motion_magnitude(self) -> float:
        """
        Calculate overall motion magnitude from recent readings.

        Returns:
            Motion magnitude in m/s^2
        """
        if not self.reading_buffer:
            self.logger.warning("No readings in buffer for motion calculation")
            return 0.0

        # Calculate magnitude of acceleration vector (removing gravity)
        magnitudes = []
        for reading in self.reading_buffer[-50:]:  # Last 50 readings (1 second at 50Hz)
            # Remove gravity component (assuming z-axis is vertical)
            accel_no_gravity = np.array([
                reading.accel_x,
                reading.accel_y,
                reading.accel_z - 9.81
            ])
            magnitude = np.linalg.norm(accel_no_gravity)
            magnitudes.append(magnitude)

        mean_magnitude = np.mean(magnitudes)

        self.logger.debug(
            "Motion magnitude calculated",
            magnitude=mean_magnitude,
            sample_count=len(magnitudes)
        )

        return mean_magnitude

    def recognize_motion_pattern(self) -> str:
        """
        Recognize current motion pattern based on acceleration data.

        Returns:
            Motion pattern: 'sedentary', 'walking', 'vigorous', or 'unknown'
        """
        if len(self.reading_buffer) < 50:
            self.logger.debug("Insufficient data for pattern recognition")
            return "unknown"

        start_time = time.time()
        magnitude = self.calculate_motion_magnitude()

        # Classify based on thresholds
        if magnitude < self.SEDENTARY_THRESHOLD:
            pattern = "sedentary"
        elif magnitude < self.WALKING_THRESHOLD:
            pattern = "walking"
        elif magnitude < self.VIGOROUS_THRESHOLD:
            pattern = "moderate"
        else:
            pattern = "vigorous"

        # Log state change if pattern changed
        if pattern != self.current_pattern:
            self.logger.log_state_change(
                "motion_pattern",
                old_state=self.current_pattern,
                new_state=pattern,
                reason=f"magnitude={magnitude:.2f}"
            )
            self.current_pattern = pattern

        duration = (time.time() - start_time) * 1000
        self.logger.log_performance(
            "pattern_recognition",
            duration,
            pattern=pattern,
            magnitude=magnitude
        )

        return pattern

    def get_activity_features(self) -> Dict[str, float]:
        """
        Extract activity features for rhythm analysis.

        Returns:
            Dictionary of activity features
        """
        if not self.reading_buffer:
            self.logger.warning("No data for feature extraction")
            return {}

        start_time = time.time()

        # Calculate features
        motion_magnitude = self.calculate_motion_magnitude()
        pattern = self.recognize_motion_pattern()

        # Calculate gyroscope features (rotation intensity)
        gyro_magnitudes = []
        for reading in self.reading_buffer[-50:]:
            gyro_mag = np.sqrt(
                reading.gyro_x**2 +
                reading.gyro_y**2 +
                reading.gyro_z**2
            )
            gyro_magnitudes.append(gyro_mag)

        rotation_intensity = np.mean(gyro_magnitudes)

        # Activity level (normalized 0-1)
        activity_level = min(motion_magnitude / 10.0, 1.0)

        features = {
            "activity_level": activity_level,
            "motion_magnitude": motion_magnitude,
            "rotation_intensity": rotation_intensity,
            "motion_pattern": pattern,
            "sedentary_score": 1.0 if pattern == "sedentary" else 0.0
        }

        duration = (time.time() - start_time) * 1000
        self.logger.log_performance("feature_extraction", duration)
        self.logger.log_data("activity_features", features)

        return features

    def get_status(self) -> Dict[str, any]:
        """
        Get current status of IMU handler.

        Returns:
            Status dictionary
        """
        return {
            "is_collecting": self.is_collecting,
            "total_readings": self.total_readings,
            "buffer_size": len(self.reading_buffer),
            "current_pattern": self.current_pattern,
            "sampling_rate": self.sampling_rate
        }
