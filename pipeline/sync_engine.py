"""
Sync Engine - Data Synchronization Coordinator
Handles multi-sensor time alignment, data integrity validation,
and missing data interpolation
"""
import time
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
import numpy as np
from collections import defaultdict

from utils.trace_logger import get_trace_logger


class SyncEngine:
    """
    Data synchronization coordinator for multi-sensor systems.
    Ensures temporal alignment and data completeness across all sensors.
    """

    # Maximum acceptable time drift between sensors (seconds)
    MAX_TIME_DRIFT = 1.0

    # Maximum gap to interpolate (seconds)
    MAX_INTERPOLATION_GAP = 60.0

    def __init__(self, sync_window: float = 1.0):
        """
        Initialize Sync Engine.

        Args:
            sync_window: Time window for synchronization in seconds (default: 1.0s)
        """
        self.logger = get_trace_logger("sync_engine")
        self.sync_window = sync_window

        # Track timestamps from different sensors
        self.sensor_timestamps = defaultdict(list)

        # Sync statistics
        self.total_syncs = 0
        self.total_interpolations = 0
        self.total_drift_corrections = 0

        self.logger.info(
            "Sync Engine initialized",
            sync_window=sync_window
        )

    def align_timestamps(
        self,
        sensor_data: Dict[str, Tuple[float, Any]]
    ) -> Dict[str, Any]:
        """
        Align data from multiple sensors to a common timestamp.

        Args:
            sensor_data: Dictionary mapping sensor name to (timestamp, data) tuples

        Returns:
            Dictionary of aligned sensor data
        """
        if not sensor_data:
            self.logger.warning("No sensor data to align")
            return {}

        start_time = time.time()

        # Extract timestamps
        timestamps = {sensor: ts for sensor, (ts, _) in sensor_data.items()}

        # Find reference timestamp (median)
        reference_ts = np.median(list(timestamps.values()))

        # Check time drift
        time_drifts = {
            sensor: abs(ts - reference_ts)
            for sensor, ts in timestamps.items()
        }

        max_drift = max(time_drifts.values())

        if max_drift > self.MAX_TIME_DRIFT:
            self.logger.warning(
                "Significant time drift detected",
                max_drift=max_drift,
                threshold=self.MAX_TIME_DRIFT,
                drifts=time_drifts
            )
            self.total_drift_corrections += 1

        # Align data to reference timestamp
        aligned_data = {
            "reference_timestamp": reference_ts,
            "max_drift": max_drift,
            "sensors": {}
        }

        for sensor, (ts, data) in sensor_data.items():
            aligned_data["sensors"][sensor] = {
                "data": data,
                "original_timestamp": ts,
                "drift": time_drifts[sensor]
            }

        self.total_syncs += 1

        duration = (time.time() - start_time) * 1000
        self.logger.log_performance(
            "timestamp_alignment",
            duration,
            max_drift=max_drift
        )

        return aligned_data

    def validate_data_integrity(
        self,
        sensor_data: Dict[str, Any],
        required_sensors: Optional[List[str]] = None
    ) -> Tuple[bool, List[str]]:
        """
        Validate data integrity across sensors.

        Args:
            sensor_data: Dictionary of sensor data
            required_sensors: List of required sensor names (optional)

        Returns:
            Tuple of (is_valid, list_of_missing_sensors)
        """
        start_time = time.time()

        missing_sensors = []

        if required_sensors:
            for sensor in required_sensors:
                if sensor not in sensor_data or sensor_data[sensor] is None:
                    missing_sensors.append(sensor)

        is_valid = len(missing_sensors) == 0

        if not is_valid:
            self.logger.warning(
                "Data integrity validation failed",
                missing_sensors=missing_sensors
            )

        duration = (time.time() - start_time) * 1000
        self.logger.log_performance("integrity_validation", duration)

        return is_valid, missing_sensors

    def interpolate_missing_data(
        self,
        timestamps: List[float],
        values: List[float],
        target_timestamps: List[float]
    ) -> List[float]:
        """
        Interpolate missing data points using linear interpolation.

        Args:
            timestamps: Known data timestamps
            values: Known data values
            target_timestamps: Timestamps where values are needed

        Returns:
            List of interpolated values
        """
        if not timestamps or not values or not target_timestamps:
            self.logger.warning("Insufficient data for interpolation")
            return []

        start_time = time.time()

        # Convert to numpy arrays
        ts_array = np.array(timestamps)
        val_array = np.array(values)
        target_array = np.array(target_timestamps)

        # Perform linear interpolation
        interpolated = np.interp(target_array, ts_array, val_array)

        # Check interpolation gaps
        for target_ts in target_timestamps:
            # Find nearest known timestamp
            nearest_idx = np.argmin(np.abs(ts_array - target_ts))
            gap = abs(ts_array[nearest_idx] - target_ts)

            if gap > self.MAX_INTERPOLATION_GAP:
                self.logger.warning(
                    "Large interpolation gap detected",
                    gap=gap,
                    threshold=self.MAX_INTERPOLATION_GAP
                )

        self.total_interpolations += len(target_timestamps)

        duration = (time.time() - start_time) * 1000
        self.logger.log_performance(
            "data_interpolation",
            duration,
            num_points=len(target_timestamps)
        )

        return interpolated.tolist()

    def fill_missing_values(
        self,
        data_series: List[Optional[float]],
        method: str = "forward_fill"
    ) -> List[float]:
        """
        Fill missing values in a data series.

        Args:
            data_series: Data series with possible None values
            method: Fill method ('forward_fill', 'backward_fill', 'mean')

        Returns:
            Data series with filled values
        """
        start_time = time.time()

        filled = data_series.copy()
        missing_count = sum(1 for x in filled if x is None)

        if missing_count == 0:
            return filled

        self.logger.debug(
            "Filling missing values",
            count=missing_count,
            method=method
        )

        if method == "forward_fill":
            # Forward fill
            last_valid = None
            for i in range(len(filled)):
                if filled[i] is not None:
                    last_valid = filled[i]
                elif last_valid is not None:
                    filled[i] = last_valid

        elif method == "backward_fill":
            # Backward fill
            next_valid = None
            for i in range(len(filled) - 1, -1, -1):
                if filled[i] is not None:
                    next_valid = filled[i]
                elif next_valid is not None:
                    filled[i] = next_valid

        elif method == "mean":
            # Fill with mean of non-None values
            valid_values = [x for x in filled if x is not None]
            if valid_values:
                mean_val = np.mean(valid_values)
                filled = [x if x is not None else mean_val for x in filled]

        # Final pass: if still None, use 0
        filled = [x if x is not None else 0.0 for x in filled]

        duration = (time.time() - start_time) * 1000
        self.logger.log_performance(
            "missing_value_fill",
            duration,
            missing_count=missing_count,
            method=method
        )

        return filled

    def synchronize_sensor_streams(
        self,
        sensor_streams: Dict[str, List[Tuple[float, Any]]],
        target_rate: float = 1.0
    ) -> Dict[str, List[Any]]:
        """
        Synchronize multiple sensor streams to a common sampling rate.

        Args:
            sensor_streams: Dictionary mapping sensor name to list of (timestamp, value) tuples
            target_rate: Target sampling rate in Hz

        Returns:
            Dictionary of synchronized sensor data
        """
        if not sensor_streams:
            self.logger.warning("No sensor streams to synchronize")
            return {}

        start_time = time.time()

        # Find time range
        all_timestamps = []
        for stream in sensor_streams.values():
            all_timestamps.extend([ts for ts, _ in stream])

        if not all_timestamps:
            return {}

        min_ts = min(all_timestamps)
        max_ts = max(all_timestamps)

        # Generate target timestamps at uniform rate
        duration_sec = max_ts - min_ts
        num_samples = int(duration_sec * target_rate)
        target_timestamps = np.linspace(min_ts, max_ts, num_samples).tolist()

        # Synchronize each stream
        synchronized = {}

        for sensor_name, stream in sensor_streams.items():
            if not stream:
                continue

            # Extract timestamps and values
            timestamps = [ts for ts, _ in stream]
            values = [val for _, val in stream]

            # Handle non-numeric values
            if isinstance(values[0], (int, float)):
                # Numeric data - interpolate
                sync_values = self.interpolate_missing_data(
                    timestamps,
                    values,
                    target_timestamps
                )
            else:
                # Non-numeric data - nearest neighbor
                sync_values = []
                for target_ts in target_timestamps:
                    nearest_idx = np.argmin([abs(ts - target_ts) for ts in timestamps])
                    sync_values.append(values[nearest_idx])

            synchronized[sensor_name] = sync_values

        duration = (time.time() - start_time) * 1000
        self.logger.log_performance(
            "stream_synchronization",
            duration,
            num_sensors=len(sensor_streams),
            num_samples=num_samples
        )

        self.logger.log_data(
            "synchronized_streams",
            {
                "num_sensors": len(synchronized),
                "num_samples": num_samples,
                "rate": target_rate,
                "duration": duration_sec
            }
        )

        return synchronized

    def calculate_sync_quality(
        self,
        sensor_data: Dict[str, Any]
    ) -> float:
        """
        Calculate synchronization quality score.

        Args:
            sensor_data: Aligned sensor data

        Returns:
            Quality score (0-1)
        """
        if not sensor_data:
            return 0.0

        # Check if data has sync metadata
        if "max_drift" not in sensor_data:
            return 1.0  # Assume perfect if no drift info

        max_drift = sensor_data.get("max_drift", 0.0)

        # Score based on drift (0 drift = 1.0, MAX_TIME_DRIFT = 0.0)
        drift_score = max(0.0, 1.0 - (max_drift / self.MAX_TIME_DRIFT))

        # Check sensor availability
        num_sensors = len(sensor_data.get("sensors", {}))
        expected_sensors = 3  # IMU, biometric, environment
        availability_score = min(1.0, num_sensors / expected_sensors)

        # Combined score
        quality = (drift_score * 0.6 + availability_score * 0.4)

        self.logger.debug(
            "Sync quality calculated",
            quality=quality,
            drift_score=drift_score,
            availability_score=availability_score
        )

        return quality

    def get_status(self) -> Dict[str, Any]:
        """
        Get current status of sync engine.

        Returns:
            Status dictionary
        """
        return {
            "total_syncs": self.total_syncs,
            "total_interpolations": self.total_interpolations,
            "total_drift_corrections": self.total_drift_corrections,
            "sync_window": self.sync_window
        }
