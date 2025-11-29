"""
Biometric Processor - Heart Rate Variability and Skin Temperature Processing
Analyzes HRV, skin temperature, and electrodermal activity (EDA)
Assesses autonomic nervous system state
"""
import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional
import numpy as np
from dataclasses import dataclass
from scipy import signal

from utils.trace_logger import get_trace_logger


@dataclass
class BiometricReading:
    """Biometric sensor reading data structure"""
    timestamp: float
    heart_rate: float  # BPM
    rr_intervals: List[float]  # R-R intervals in ms
    skin_temp: float  # Celsius
    eda: float  # Electrodermal activity (microsiemens)


class BiometricProcessor:
    """
    Processes biometric signals for physiological state assessment.
    Calculates HRV metrics, temperature trends, and stress indicators.
    """

    # Normal physiological ranges
    HR_MIN = 40  # BPM
    HR_MAX = 200  # BPM
    TEMP_MIN = 30.0  # Celsius
    TEMP_MAX = 38.0  # Celsius

    def __init__(self, sampling_rate: float = 1.0):
        """
        Initialize Biometric Processor.

        Args:
            sampling_rate: Sampling frequency in Hz (default: 1Hz for biometrics)
        """
        self.logger = get_trace_logger("biometric_processor")
        self.sampling_rate = sampling_rate
        self.sampling_interval = 1.0 / sampling_rate

        # Data buffers
        self.reading_buffer = []
        self.buffer_size = int(sampling_rate * 300)  # 5 minute buffer

        # RR intervals for HRV analysis
        self.rr_buffer = []
        self.rr_buffer_size = 100  # Last 100 RR intervals

        # State tracking
        self.is_collecting = False
        self.total_readings = 0
        self.current_stress_level = "unknown"

        self.logger.info(
            "Biometric Processor initialized",
            sampling_rate=sampling_rate,
            buffer_size=self.buffer_size
        )

    async def start_collection(self):
        """Start biometric data collection"""
        if self.is_collecting:
            self.logger.warning("Biometric collection already running")
            return

        self.logger.log_state_change(
            "biometric_processor",
            old_state="stopped",
            new_state="collecting",
            reason="start_collection called"
        )

        self.is_collecting = True
        self.logger.info("Biometric collection started")

        try:
            while self.is_collecting:
                reading = await self._read_sensor()
                self._process_reading(reading)
                await asyncio.sleep(self.sampling_interval)
        except Exception as e:
            self.logger.error("Error in biometric collection loop", error=e)
            self.is_collecting = False
            raise

    async def stop_collection(self):
        """Stop biometric data collection"""
        self.logger.log_state_change(
            "biometric_processor",
            old_state="collecting",
            new_state="stopped",
            reason="stop_collection called"
        )

        self.is_collecting = False
        self.logger.info("Biometric collection stopped", total_readings=self.total_readings)

    async def _read_sensor(self) -> BiometricReading:
        """
        Read biometric sensors.
        In production, this would interface with actual hardware.

        Returns:
            BiometricReading object
        """
        start_time = time.time()

        # Simulate realistic biometric readings
        timestamp = time.time()

        # Heart rate with circadian variation
        hour = datetime.now().hour
        base_hr = 60 + 10 * np.sin(2 * np.pi * (hour - 6) / 24)  # Circadian rhythm
        heart_rate = max(self.HR_MIN, min(self.HR_MAX, base_hr + np.random.normal(0, 5)))

        # Generate RR intervals (milliseconds between heartbeats)
        # Normal RR interval is ~1000ms at 60 BPM
        mean_rr = 60000 / heart_rate
        rr_intervals = [
            mean_rr + np.random.normal(0, 50) for _ in range(5)
        ]

        # Skin temperature with small variations
        skin_temp = 32.0 + np.random.normal(0, 0.3)

        # Electrodermal activity (stress indicator)
        eda = 2.0 + np.random.normal(0, 0.5)

        reading = BiometricReading(
            timestamp=timestamp,
            heart_rate=heart_rate,
            rr_intervals=rr_intervals,
            skin_temp=skin_temp,
            eda=eda
        )

        duration = (time.time() - start_time) * 1000
        self.logger.log_performance("sensor_read", duration, sensor="biometric")

        return reading

    def _process_reading(self, reading: BiometricReading):
        """
        Process biometric reading and update buffers.

        Args:
            reading: Biometric reading to process
        """
        # Validate reading
        if not self._validate_reading(reading):
            self.logger.warning(
                "Invalid biometric reading",
                hr=reading.heart_rate,
                temp=reading.skin_temp
            )
            return

        self.reading_buffer.append(reading)
        self.total_readings += 1

        # Update RR interval buffer
        self.rr_buffer.extend(reading.rr_intervals)
        if len(self.rr_buffer) > self.rr_buffer_size:
            self.rr_buffer = self.rr_buffer[-self.rr_buffer_size:]

        # Maintain buffer size
        if len(self.reading_buffer) > self.buffer_size:
            self.reading_buffer.pop(0)

        # Log data periodically
        if self.total_readings % 60 == 0:  # Every minute
            self.logger.log_data(
                "biometric_reading",
                {
                    "timestamp": reading.timestamp,
                    "heart_rate": reading.heart_rate,
                    "skin_temp": reading.skin_temp,
                    "eda": reading.eda,
                    "buffer_size": len(self.reading_buffer)
                }
            )

    def _validate_reading(self, reading: BiometricReading) -> bool:
        """
        Validate biometric reading is within physiological ranges.

        Args:
            reading: Reading to validate

        Returns:
            True if valid, False otherwise
        """
        if reading.heart_rate < self.HR_MIN or reading.heart_rate > self.HR_MAX:
            return False
        if reading.skin_temp < self.TEMP_MIN or reading.skin_temp > self.TEMP_MAX:
            return False
        return True

    def calculate_hrv_metrics(self) -> Dict[str, float]:
        """
        Calculate Heart Rate Variability metrics from RR intervals.

        Returns:
            Dictionary of HRV metrics (RMSSD, SDNN, pNN50, etc.)
        """
        if len(self.rr_buffer) < 20:
            self.logger.debug("Insufficient RR intervals for HRV calculation")
            return {}

        start_time = time.time()

        rr_array = np.array(self.rr_buffer)

        # Time domain metrics
        # RMSSD: Root Mean Square of Successive Differences
        diff_rr = np.diff(rr_array)
        rmssd = np.sqrt(np.mean(diff_rr**2))

        # SDNN: Standard Deviation of NN intervals
        sdnn = np.std(rr_array)

        # pNN50: Percentage of successive RR intervals that differ by more than 50ms
        nn50 = np.sum(np.abs(diff_rr) > 50)
        pnn50 = (nn50 / len(diff_rr)) * 100 if len(diff_rr) > 0 else 0

        # Mean heart rate
        mean_hr = 60000 / np.mean(rr_array)

        metrics = {
            "hrv_rmssd": float(rmssd),
            "hrv_sdnn": float(sdnn),
            "hrv_pnn50": float(pnn50),
            "mean_hr": float(mean_hr)
        }

        duration = (time.time() - start_time) * 1000
        self.logger.log_performance("hrv_calculation", duration)
        self.logger.log_data("hrv_metrics", metrics)

        return metrics

    def assess_autonomic_state(self) -> Dict[str, float]:
        """
        Assess autonomic nervous system state (sympathetic/parasympathetic balance).

        Returns:
            Dictionary with autonomic state indicators
        """
        if not self.reading_buffer:
            self.logger.warning("No data for autonomic assessment")
            return {}

        start_time = time.time()

        # Get HRV metrics
        hrv_metrics = self.calculate_hrv_metrics()
        if not hrv_metrics:
            return {}

        # Recent EDA values
        recent_eda = [r.eda for r in self.reading_buffer[-60:]]  # Last minute
        mean_eda = np.mean(recent_eda)
        eda_slope = np.polyfit(range(len(recent_eda)), recent_eda, 1)[0]

        # Stress assessment based on HRV and EDA
        # High RMSSD = more parasympathetic (relaxed)
        # Low RMSSD = more sympathetic (stressed)
        # High EDA = more stressed
        rmssd = hrv_metrics.get("hrv_rmssd", 50)

        # Normalize stress score (0 = relaxed, 1 = stressed)
        hrv_stress = max(0, min(1, (100 - rmssd) / 100))
        eda_stress = max(0, min(1, mean_eda / 10))

        stress_score = (hrv_stress * 0.6 + eda_stress * 0.4)

        # Classify stress level
        if stress_score < 0.3:
            stress_level = "relaxed"
        elif stress_score < 0.6:
            stress_level = "moderate"
        else:
            stress_level = "stressed"

        # Log state change
        if stress_level != self.current_stress_level:
            self.logger.log_state_change(
                "stress_level",
                old_state=self.current_stress_level,
                new_state=stress_level,
                reason=f"stress_score={stress_score:.2f}"
            )
            self.current_stress_level = stress_level

        assessment = {
            "stress_score": stress_score,
            "stress_level": stress_level,
            "parasympathetic_tone": 1 - hrv_stress,
            "sympathetic_tone": hrv_stress,
            "eda_mean": mean_eda,
            "eda_trend": "increasing" if eda_slope > 0.01 else "decreasing" if eda_slope < -0.01 else "stable"
        }

        duration = (time.time() - start_time) * 1000
        self.logger.log_performance("autonomic_assessment", duration)
        self.logger.log_data("autonomic_state", assessment)

        return assessment

    def get_temperature_features(self) -> Dict[str, float]:
        """
        Extract temperature-related features.

        Returns:
            Dictionary of temperature features
        """
        if not self.reading_buffer:
            return {}

        # Recent temperature readings (last 5 minutes)
        recent_temps = [r.skin_temp for r in self.reading_buffer[-300:]]

        mean_temp = np.mean(recent_temps)
        temp_std = np.std(recent_temps)

        # Temperature trend (increasing/decreasing)
        if len(recent_temps) > 10:
            temp_slope = np.polyfit(range(len(recent_temps)), recent_temps, 1)[0]
        else:
            temp_slope = 0

        features = {
            "skin_temp": mean_temp,
            "temp_variability": temp_std,
            "temp_trend": temp_slope
        }

        self.logger.debug("Temperature features extracted", **features)

        return features

    def get_biometric_features(self) -> Dict[str, float]:
        """
        Extract comprehensive biometric features for rhythm analysis.

        Returns:
            Dictionary of biometric features
        """
        if not self.reading_buffer:
            self.logger.warning("No data for biometric feature extraction")
            return {}

        start_time = time.time()

        # Combine all features
        features = {}
        features.update(self.calculate_hrv_metrics())
        features.update(self.assess_autonomic_state())
        features.update(self.get_temperature_features())

        duration = (time.time() - start_time) * 1000
        self.logger.log_performance("biometric_feature_extraction", duration)
        self.logger.log_data("biometric_features", features)

        return features

    def get_status(self) -> Dict[str, any]:
        """
        Get current status of biometric processor.

        Returns:
            Status dictionary
        """
        return {
            "is_collecting": self.is_collecting,
            "total_readings": self.total_readings,
            "buffer_size": len(self.reading_buffer),
            "rr_buffer_size": len(self.rr_buffer),
            "current_stress_level": self.current_stress_level,
            "sampling_rate": self.sampling_rate
        }
