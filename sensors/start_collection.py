"""
Start Sensor Data Collection
Main entry point for starting all sensor data collection
"""
import asyncio
import signal
import sys
from datetime import datetime

from sensors.imu_handler import IMUHandler
from sensors.biometric_processor import BiometricProcessor
from sensors.environment_monitor import EnvironmentMonitor
from pipeline.stream_processor import StreamProcessor
from storage.influxdb_client import InfluxDBClient
from storage.redis_cache import RedisCache
from utils.trace_logger import get_trace_logger


class SensorCollectionSystem:
    """
    Main sensor collection system coordinator.
    Manages all sensors, pipeline, and storage components.
    """

    def __init__(self):
        """Initialize the sensor collection system"""
        self.logger = get_trace_logger("sensor_collection_system")

        self.logger.info("=" * 60)
        self.logger.info("DayPilot Perception Core - Sensor Collection System")
        self.logger.info("=" * 60)

        # Initialize components
        self.logger.info("Initializing components...")

        # Sensors
        self.imu_handler = IMUHandler(sampling_rate=50.0)
        self.biometric_processor = BiometricProcessor(sampling_rate=1.0)
        self.environment_monitor = EnvironmentMonitor(sampling_rate=0.1)

        # Pipeline
        self.stream_processor = StreamProcessor(
            imu_handler=self.imu_handler,
            biometric_processor=self.biometric_processor,
            environment_monitor=self.environment_monitor,
            output_interval=900.0  # 15 minutes
        )

        # Storage
        self.influx_client = InfluxDBClient()
        self.redis_cache = RedisCache()

        # State
        self.is_running = False

        self.logger.info("All components initialized successfully")

    async def start(self):
        """Start the sensor collection system"""
        self.logger.info("Starting sensor collection system...")

        try:
            # Connect to storage
            self.logger.info("Connecting to storage backends...")
            self.influx_client.connect()
            self.redis_cache.connect()

            # Start stream processing (which starts all sensors)
            self.logger.info("Starting stream processor...")
            self.is_running = True

            await self.stream_processor.start_processing()

        except Exception as e:
            self.logger.error("Error starting sensor collection system", error=e)
            await self.stop()
            raise

    async def stop(self):
        """Stop the sensor collection system"""
        self.logger.info("Stopping sensor collection system...")

        self.is_running = False

        # Stop stream processor
        await self.stream_processor.stop_processing()

        # Disconnect from storage
        self.influx_client.disconnect()
        self.redis_cache.disconnect()

        self.logger.info("Sensor collection system stopped")
        self.logger.info("=" * 60)

    async def run_for_duration(self, duration_seconds: float = 60.0):
        """
        Run the system for a specified duration (for testing).

        Args:
            duration_seconds: How long to run in seconds
        """
        self.logger.info(f"Running system for {duration_seconds} seconds...")

        await self.start()

        # Wait for specified duration
        await asyncio.sleep(duration_seconds)

        await self.stop()

        # Print summary
        self._print_summary()

    def _print_summary(self):
        """Print system summary to logs"""
        self.logger.info("=" * 60)
        self.logger.info("System Summary")
        self.logger.info("=" * 60)

        # Stream processor status
        stream_status = self.stream_processor.get_status()
        self.logger.info(
            "Stream Processor",
            total_outputs=stream_status["total_outputs"],
            buffer_size=stream_status["buffer_size"]
        )

        # Sensor statuses
        imu_status = self.imu_handler.get_status()
        self.logger.info(
            "IMU Handler",
            total_readings=imu_status["total_readings"],
            current_pattern=imu_status["current_pattern"]
        )

        biometric_status = self.biometric_processor.get_status()
        self.logger.info(
            "Biometric Processor",
            total_readings=biometric_status["total_readings"],
            stress_level=biometric_status["current_stress_level"]
        )

        environment_status = self.environment_monitor.get_status()
        self.logger.info(
            "Environment Monitor",
            total_readings=environment_status["total_readings"],
            light_phase=environment_status["current_light_phase"]
        )

        # Storage statuses
        influx_status = self.influx_client.get_status()
        self.logger.info(
            "InfluxDB Client",
            total_writes=influx_status["total_writes"],
            write_errors=influx_status["write_errors"]
        )

        redis_status = self.redis_cache.get_status()
        self.logger.info(
            "Redis Cache",
            total_sets=redis_status["total_sets"],
            hit_rate=redis_status.get("hit_rate", 0.0)
        )

        self.logger.info("=" * 60)


async def main():
    """Main entry point"""
    # Create system
    system = SensorCollectionSystem()

    # Setup signal handlers for graceful shutdown
    def signal_handler(sig, frame):
        logger = get_trace_logger("main")
        logger.info("Received shutdown signal, stopping system...")
        asyncio.create_task(system.stop())

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Run system for 60 seconds (for demonstration)
    # In production, you would run indefinitely
    await system.run_for_duration(duration_seconds=60.0)


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())
