"""
Environment Monitor - Light Intensity and Sleep Quality Monitoring
Tracks ambient light for circadian rhythm synchronization
Monitors environmental factors affecting sleep quality
"""
import asyncio
import time
from datetime import datetime, time as dt_time
from typing import Dict, Optional
import numpy as np
from dataclasses import dataclass
import math

from utils.trace_logger import get_trace_logger


@dataclass
class EnvironmentReading:
    """Environmental sensor reading data structure"""
    timestamp: float
    light_intensity: float  # Lux
    ambient_temp: float  # Celsius
    humidity: float  # Percentage
    noise_level: float  # Decibels


class EnvironmentMonitor:
    """
    Monitors environmental conditions affecting circadian rhythms and sleep.
    Tracks light intensity, temperature, humidity, and noise levels.
    """

    # Light intensity thresholds (lux)
    DARKNESS_THRESHOLD = 10  # Night/sleep conditions
    DIM_LIGHT_THRESHOLD = 100  # Indoor lighting
    BRIGHT_LIGHT_THRESHOLD = 1000  # Daylight

    # Sleep quality thresholds
    OPTIMAL_SLEEP_TEMP_MIN = 15.5  # Celsius
    OPTIMAL_SLEEP_TEMP_MAX = 19.5  # Celsius
    OPTIMAL_HUMIDITY_MIN = 30  # Percentage
    OPTIMAL_HUMIDITY_MAX = 50  # Percentage
    NOISE_SLEEP_THRESHOLD = 40  # Decibels

    def __init__(self, sampling_rate: float = 0.1):
        """
        Initialize Environment Monitor.

        Args:
            sampling_rate: Sampling frequency in Hz (default: 0.1Hz = every 10 seconds)
        """
        self.logger = get_trace_logger("environment_monitor")
        self.sampling_rate = sampling_rate
        self.sampling_interval = 1.0 / sampling_rate

        # Data buffers
        self.reading_buffer = []
        self.buffer_size = int(sampling_rate * 3600)  # 1 hour buffer

        # State tracking
        self.is_collecting = False
        self.total_readings = 0
        self.current_light_phase = "unknown"
        self.sleep_detected = False

        self.logger.info(
            "Environment Monitor initialized",
            sampling_rate=sampling_rate,
            buffer_size=self.buffer_size
        )

    async def start_collection(self):
        """Start environmental data collection"""
        if self.is_collecting:
            self.logger.warning("Environment collection already running")
            return

        self.logger.log_state_change(
            "environment_monitor",
            old_state="stopped",
            new_state="collecting",
            reason="start_collection called"
        )

        self.is_collecting = True
        self.logger.info("Environment collection started")

        try:
            while self.is_collecting:
                reading = await self._read_sensor()
                self._process_reading(reading)
                await asyncio.sleep(self.sampling_interval)
        except Exception as e:
            self.logger.error("Error in environment collection loop", error=e)
            self.is_collecting = False
            raise

    async def stop_collection(self):
        """Stop environmental data collection"""
        self.logger.log_state_change(
            "environment_monitor",
            old_state="collecting",
            new_state="stopped",
            reason="stop_collection called"
        )

        self.is_collecting = False
        self.logger.info("Environment collection stopped", total_readings=self.total_readings)

    async def _read_sensor(self) -> EnvironmentReading:
        """
        Read environmental sensors.
        In production, this would interface with actual hardware.

        Returns:
            EnvironmentReading object
        """
        start_time = time.time()

        # Simulate realistic environmental readings with circadian patterns
        timestamp = time.time()
        current_hour = datetime.now().hour
        current_minute = datetime.now().minute

        # Light intensity with realistic day/night cycle
        # Peak at noon, darkness at night
        solar_angle = (current_hour + current_minute / 60 - 6) / 12 * math.pi
        if 6 <= current_hour < 20:  # Daytime
            base_light = 500 + 1500 * max(0, math.sin(solar_angle))
            light_intensity = base_light + np.random.normal(0, 100)
        else:  # Nighttime
            light_intensity = np.random.uniform(0, 20)  # Very low light

        # Ambient temperature (cooler at night)
        night_factor = 1 - 0.3 * max(0, math.cos(solar_angle))
        ambient_temp = 20 + 5 * night_factor + np.random.normal(0, 1)

        # Humidity
        humidity = 40 + np.random.normal(0, 5)
        humidity = max(20, min(80, humidity))

        # Noise level (quieter at night)
        base_noise = 35 if 22 <= current_hour or current_hour < 7 else 50
        noise_level = base_noise + np.random.normal(0, 5)

        reading = EnvironmentReading(
            timestamp=timestamp,
            light_intensity=max(0, light_intensity),
            ambient_temp=ambient_temp,
            humidity=humidity,
            noise_level=max(0, noise_level)
        )

        duration = (time.time() - start_time) * 1000
        self.logger.log_performance("sensor_read", duration, sensor="environment")

        return reading

    def _process_reading(self, reading: EnvironmentReading):
        """
        Process environment reading and update buffers.

        Args:
            reading: Environment reading to process
        """
        self.reading_buffer.append(reading)
        self.total_readings += 1

        # Maintain buffer size
        if len(self.reading_buffer) > self.buffer_size:
            self.reading_buffer.pop(0)

        # Detect light phase changes
        self._detect_light_phase(reading)

        # Detect sleep conditions
        self._detect_sleep_conditions(reading)

        # Log data periodically (every 60 readings = 10 minutes at 0.1Hz)
        if self.total_readings % 60 == 0:
            self.logger.log_data(
                "environment_reading",
                {
                    "timestamp": reading.timestamp,
                    "light_intensity": reading.light_intensity,
                    "ambient_temp": reading.ambient_temp,
                    "humidity": reading.humidity,
                    "noise_level": reading.noise_level,
                    "buffer_size": len(self.reading_buffer)
                }
            )

    def _detect_light_phase(self, reading: EnvironmentReading):
        """
        Detect current light phase (darkness, dim, bright).

        Args:
            reading: Current environment reading
        """
        if reading.light_intensity < self.DARKNESS_THRESHOLD:
            phase = "darkness"
        elif reading.light_intensity < self.DIM_LIGHT_THRESHOLD:
            phase = "dim"
        elif reading.light_intensity < self.BRIGHT_LIGHT_THRESHOLD:
            phase = "indoor"
        else:
            phase = "bright"

        # Log state change
        if phase != self.current_light_phase:
            self.logger.log_state_change(
                "light_phase",
                old_state=self.current_light_phase,
                new_state=phase,
                reason=f"light_intensity={reading.light_intensity:.1f}"
            )
            self.current_light_phase = phase

    def _detect_sleep_conditions(self, reading: EnvironmentReading):
        """
        Detect if conditions are conducive to sleep.

        Args:
            reading: Current environment reading
        """
        is_dark = reading.light_intensity < self.DARKNESS_THRESHOLD
        temp_optimal = (self.OPTIMAL_SLEEP_TEMP_MIN <=
                       reading.ambient_temp <=
                       self.OPTIMAL_SLEEP_TEMP_MAX)
        quiet = reading.noise_level < self.NOISE_SLEEP_THRESHOLD

        sleep_conditions = is_dark and temp_optimal and quiet

        # Log state change
        if sleep_conditions != self.sleep_detected:
            self.logger.log_state_change(
                "sleep_conditions",
                old_state="detected" if self.sleep_detected else "not_detected",
                new_state="detected" if sleep_conditions else "not_detected",
                reason=f"dark={is_dark}, temp_ok={temp_optimal}, quiet={quiet}"
            )
            self.sleep_detected = sleep_conditions

    def calculate_circadian_phase(self) -> float:
        """
        Calculate estimated circadian phase based on light exposure.

        Returns:
            Circadian phase in hours (0-24)
        """
        if not self.reading_buffer:
            self.logger.debug("No data for circadian phase calculation")
            return 0.0

        # Use current time as primary indicator
        # In production, this would use accumulated light exposure data
        current_time = datetime.now()
        phase = current_time.hour + current_time.minute / 60.0

        self.logger.debug("Circadian phase calculated", phase=phase)

        return phase

    def assess_sleep_quality_environment(self) -> Dict[str, any]:
        """
        Assess environmental sleep quality based on recent conditions.

        Returns:
            Dictionary with sleep quality assessment
        """
        if not self.reading_buffer:
            self.logger.warning("No data for sleep quality assessment")
            return {}

        start_time = time.time()

        # Analyze last hour of data
        recent_readings = self.reading_buffer[-360:] if len(self.reading_buffer) >= 360 else self.reading_buffer

        # Calculate averages
        avg_light = np.mean([r.light_intensity for r in recent_readings])
        avg_temp = np.mean([r.ambient_temp for r in recent_readings])
        avg_humidity = np.mean([r.humidity for r in recent_readings])
        avg_noise = np.mean([r.noise_level for r in recent_readings])

        # Score each factor (0-1, higher is better for sleep)
        light_score = 1.0 if avg_light < self.DARKNESS_THRESHOLD else max(0, 1 - avg_light / 100)

        temp_score = 1.0 if (self.OPTIMAL_SLEEP_TEMP_MIN <= avg_temp <= self.OPTIMAL_SLEEP_TEMP_MAX) else 0.5

        humidity_score = 1.0 if (self.OPTIMAL_HUMIDITY_MIN <= avg_humidity <= self.OPTIMAL_HUMIDITY_MAX) else 0.7

        noise_score = max(0, 1 - (avg_noise - 30) / 40)

        # Overall sleep environment quality (0-1)
        overall_score = (
            light_score * 0.4 +
            temp_score * 0.3 +
            noise_score * 0.2 +
            humidity_score * 0.1
        )

        assessment = {
            "sleep_environment_score": overall_score,
            "light_score": light_score,
            "temperature_score": temp_score,
            "noise_score": noise_score,
            "humidity_score": humidity_score,
            "avg_light_intensity": avg_light,
            "avg_temperature": avg_temp,
            "avg_noise": avg_noise,
            "conditions_optimal": overall_score > 0.7
        }

        duration = (time.time() - start_time) * 1000
        self.logger.log_performance("sleep_quality_assessment", duration)
        self.logger.log_data("sleep_environment_assessment", assessment)

        return assessment

    def get_light_exposure_features(self) -> Dict[str, float]:
        """
        Extract light exposure features for circadian analysis.

        Returns:
            Dictionary of light exposure features
        """
        if not self.reading_buffer:
            return {}

        # Last hour of light data
        recent_light = [r.light_intensity for r in self.reading_buffer[-360:]]

        mean_light = np.mean(recent_light)
        max_light = np.max(recent_light)

        # Calculate time in bright light (supports circadian rhythm)
        bright_time_ratio = sum(1 for l in recent_light if l > self.BRIGHT_LIGHT_THRESHOLD) / len(recent_light)

        features = {
            "light_intensity": mean_light,
            "max_light_exposure": max_light,
            "bright_light_ratio": bright_time_ratio,
            "circadian_phase": self.calculate_circadian_phase()
        }

        self.logger.debug("Light exposure features extracted", **features)

        return features

    def get_environment_features(self) -> Dict[str, any]:
        """
        Extract comprehensive environmental features for rhythm analysis.

        Returns:
            Dictionary of environmental features
        """
        if not self.reading_buffer:
            self.logger.warning("No data for environment feature extraction")
            return {}

        start_time = time.time()

        # Combine all features
        features = {}
        features.update(self.get_light_exposure_features())
        features.update(self.assess_sleep_quality_environment())

        duration = (time.time() - start_time) * 1000
        self.logger.log_performance("environment_feature_extraction", duration)
        self.logger.log_data("environment_features", features)

        return features

    def get_status(self) -> Dict[str, any]:
        """
        Get current status of environment monitor.

        Returns:
            Status dictionary
        """
        return {
            "is_collecting": self.is_collecting,
            "total_readings": self.total_readings,
            "buffer_size": len(self.reading_buffer),
            "current_light_phase": self.current_light_phase,
            "sleep_detected": self.sleep_detected,
            "sampling_rate": self.sampling_rate
        }
