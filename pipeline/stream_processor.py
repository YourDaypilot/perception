"""
Stream Processor - Real-time Data Stream Processing Engine
Handles multi-source data synchronization, buffering, and flow control
"""
import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
from collections import deque
import numpy as np

from utils.trace_logger import get_trace_logger
from sensors.imu_handler import IMUHandler
from sensors.biometric_processor import BiometricProcessor
from sensors.environment_monitor import EnvironmentMonitor


class StreamProcessor:
    """
    Real-time data stream processing engine.
    Coordinates multiple sensor data streams, synchronizes timestamps,
    and manages data flow to downstream systems.
    """

    def __init__(
        self,
        imu_handler: Optional[IMUHandler] = None,
        biometric_processor: Optional[BiometricProcessor] = None,
        environment_monitor: Optional[EnvironmentMonitor] = None,
        output_interval: float = 900.0  # 15 minutes
    ):
        """
        Initialize Stream Processor.

        Args:
            imu_handler: IMU handler instance
            biometric_processor: Biometric processor instance
            environment_monitor: Environment monitor instance
            output_interval: Interval for feature output in seconds (default: 15 minutes)
        """
        self.logger = get_trace_logger("stream_processor")

        # Sensor instances
        self.imu_handler = imu_handler or IMUHandler()
        self.biometric_processor = biometric_processor or BiometricProcessor()
        self.environment_monitor = environment_monitor or EnvironmentMonitor()

        # Configuration
        self.output_interval = output_interval
        self.last_output_time = time.time()

        # Stream buffers
        self.stream_buffer = deque(maxlen=1000)

        # State tracking
        self.is_processing = False
        self.total_outputs = 0

        # Health monitoring
        self.sensor_health = {
            "imu": True,
            "biometric": True,
            "environment": True
        }

        self.logger.info(
            "Stream Processor initialized",
            output_interval=output_interval
        )

    async def start_processing(self):
        """Start the stream processing pipeline"""
        if self.is_processing:
            self.logger.warning("Stream processing already running")
            return

        self.logger.log_state_change(
            "stream_processor",
            old_state="stopped",
            new_state="processing",
            reason="start_processing called"
        )

        self.is_processing = True
        self.logger.info("Stream processing started")

        # Start all sensor collection tasks concurrently
        tasks = [
            asyncio.create_task(self.imu_handler.start_collection()),
            asyncio.create_task(self.biometric_processor.start_collection()),
            asyncio.create_task(self.environment_monitor.start_collection()),
            asyncio.create_task(self._processing_loop())
        ]

        try:
            await asyncio.gather(*tasks)
        except Exception as e:
            self.logger.error("Error in stream processing", error=e)
            await self.stop_processing()
            raise

    async def stop_processing(self):
        """Stop the stream processing pipeline"""
        self.logger.log_state_change(
            "stream_processor",
            old_state="processing",
            new_state="stopped",
            reason="stop_processing called"
        )

        self.is_processing = False

        # Stop all sensors
        await asyncio.gather(
            self.imu_handler.stop_collection(),
            self.biometric_processor.stop_collection(),
            self.environment_monitor.stop_collection()
        )

        self.logger.info("Stream processing stopped", total_outputs=self.total_outputs)

    async def _processing_loop(self):
        """Main processing loop for stream data"""
        self.logger.info("Processing loop started")

        while self.is_processing:
            try:
                # Check if it's time to output features
                current_time = time.time()
                if current_time - self.last_output_time >= self.output_interval:
                    await self._process_and_output()
                    self.last_output_time = current_time

                # Monitor sensor health
                self._check_sensor_health()

                # Sleep for a short interval
                await asyncio.sleep(1.0)

            except Exception as e:
                self.logger.error("Error in processing loop", error=e)
                await asyncio.sleep(5.0)  # Back off on error

    async def _process_and_output(self):
        """Process sensor data and generate output"""
        start_time = time.time()

        self.logger.info("Processing sensor data for output")

        try:
            # Collect features from all sensors
            imu_features = self.imu_handler.get_activity_features()
            biometric_features = self.biometric_processor.get_biometric_features()
            environment_features = self.environment_monitor.get_environment_features()

            # Synchronize and merge features
            merged_features = self._merge_features(
                imu_features,
                biometric_features,
                environment_features
            )

            # Calculate data quality score
            quality_score = self._calculate_quality_score(
                imu_features,
                biometric_features,
                environment_features
            )

            # Create output packet
            output = {
                "timestamp": datetime.now().isoformat(),
                "user_id": "user_123",  # In production, this would be dynamic
                "features": merged_features,
                "quality_score": quality_score
            }

            # Add to stream buffer
            self.stream_buffer.append(output)
            self.total_outputs += 1

            # Log output
            self.logger.log_data("stream_output", output)

            duration = (time.time() - start_time) * 1000
            self.logger.log_performance(
                "process_and_output",
                duration,
                quality_score=quality_score
            )

        except Exception as e:
            self.logger.error("Error processing and outputting data", error=e)
            raise

    def _merge_features(
        self,
        imu_features: Dict[str, Any],
        biometric_features: Dict[str, Any],
        environment_features: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Merge features from multiple sensors into a unified feature vector.

        Args:
            imu_features: Features from IMU handler
            biometric_features: Features from biometric processor
            environment_features: Features from environment monitor

        Returns:
            Merged feature dictionary
        """
        start_time = time.time()

        merged = {}

        # Add IMU features
        merged["activity_level"] = imu_features.get("activity_level", 0.0)
        merged["motion_pattern"] = imu_features.get("motion_pattern", "unknown")

        # Add biometric features
        merged["hrv_rmssd"] = biometric_features.get("hrv_rmssd", 0.0)
        merged["mean_hr"] = biometric_features.get("mean_hr", 0.0)
        merged["skin_temp"] = biometric_features.get("skin_temp", 0.0)
        merged["stress_score"] = biometric_features.get("stress_score", 0.0)

        # Add environment features
        merged["light_intensity"] = environment_features.get("light_intensity", 0.0)
        merged["circadian_phase"] = environment_features.get("circadian_phase", 0.0)
        merged["sleep_environment_score"] = environment_features.get("sleep_environment_score", 0.0)

        duration = (time.time() - start_time) * 1000
        self.logger.log_performance("feature_merge", duration)

        return merged

    def _calculate_quality_score(
        self,
        imu_features: Dict,
        biometric_features: Dict,
        environment_features: Dict
    ) -> float:
        """
        Calculate data quality score based on feature availability and validity.

        Args:
            imu_features: IMU features
            biometric_features: Biometric features
            environment_features: Environment features

        Returns:
            Quality score (0-1)
        """
        # Check feature availability
        imu_quality = 1.0 if imu_features else 0.0
        biometric_quality = 1.0 if biometric_features else 0.0
        environment_quality = 1.0 if environment_features else 0.0

        # Weighted average (biometric and IMU are more critical)
        quality_score = (
            imu_quality * 0.4 +
            biometric_quality * 0.4 +
            environment_quality * 0.2
        )

        self.logger.debug(
            "Quality score calculated",
            score=quality_score,
            imu_quality=imu_quality,
            biometric_quality=biometric_quality,
            environment_quality=environment_quality
        )

        return quality_score

    def _check_sensor_health(self):
        """Check health status of all sensors"""
        # Get status from each sensor
        imu_status = self.imu_handler.get_status()
        biometric_status = self.biometric_processor.get_status()
        environment_status = self.environment_monitor.get_status()

        # Update health status
        new_health = {
            "imu": imu_status.get("is_collecting", False),
            "biometric": biometric_status.get("is_collecting", False),
            "environment": environment_status.get("is_collecting", False)
        }

        # Log health changes
        for sensor, healthy in new_health.items():
            if healthy != self.sensor_health.get(sensor, False):
                self.logger.log_state_change(
                    f"sensor_health_{sensor}",
                    old_state="healthy" if self.sensor_health.get(sensor) else "unhealthy",
                    new_state="healthy" if healthy else "unhealthy",
                    reason="health check"
                )

        self.sensor_health = new_health

        # Log warning if any sensor is unhealthy
        unhealthy_sensors = [s for s, h in new_health.items() if not h]
        if unhealthy_sensors:
            self.logger.warning(
                "Unhealthy sensors detected",
                sensors=unhealthy_sensors
            )

    def get_latest_output(self) -> Optional[Dict]:
        """
        Get the most recent output from the stream buffer.

        Returns:
            Latest output dictionary or None
        """
        if self.stream_buffer:
            return self.stream_buffer[-1]
        return None

    def get_recent_outputs(self, count: int = 10) -> List[Dict]:
        """
        Get recent outputs from the stream buffer.

        Args:
            count: Number of recent outputs to retrieve

        Returns:
            List of output dictionaries
        """
        return list(self.stream_buffer)[-count:]

    def get_status(self) -> Dict[str, Any]:
        """
        Get current status of stream processor.

        Returns:
            Status dictionary
        """
        return {
            "is_processing": self.is_processing,
            "total_outputs": self.total_outputs,
            "buffer_size": len(self.stream_buffer),
            "sensor_health": self.sensor_health,
            "output_interval": self.output_interval,
            "time_since_last_output": time.time() - self.last_output_time
        }
