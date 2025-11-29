"""
Example Usage of DayPilot Perception Core
Demonstrates basic usage of all components
"""
import asyncio
from datetime import datetime

from sensors.imu_handler import IMUHandler
from sensors.biometric_processor import BiometricProcessor
from sensors.environment_monitor import EnvironmentMonitor
from pipeline.stream_processor import StreamProcessor
from pipeline.feature_extractor import FeatureExtractor
from pipeline.sync_engine import SyncEngine
from storage.influxdb_client import InfluxDBClient
from storage.redis_cache import RedisCache
from utils.trace_logger import get_trace_logger


async def example_sensor_usage():
    """Example of using individual sensors"""
    logger = get_trace_logger("example")

    logger.info("=" * 60)
    logger.info("Example 1: Individual Sensor Usage")
    logger.info("=" * 60)

    # Create IMU handler
    imu = IMUHandler(sampling_rate=50.0)

    # Start collection in background
    collection_task = asyncio.create_task(imu.start_collection())

    # Let it collect for 5 seconds
    await asyncio.sleep(5.0)

    # Get activity features
    features = imu.get_activity_features()
    logger.info("IMU Features extracted", **features)

    # Stop collection
    await imu.stop_collection()

    # Wait for task to complete
    try:
        await asyncio.wait_for(collection_task, timeout=1.0)
    except asyncio.TimeoutError:
        pass

    logger.info("Example 1 completed")


async def example_pipeline_usage():
    """Example of using the full pipeline"""
    logger = get_trace_logger("example")

    logger.info("=" * 60)
    logger.info("Example 2: Full Pipeline Usage")
    logger.info("=" * 60)

    # Create all components
    imu = IMUHandler()
    biometric = BiometricProcessor()
    environment = EnvironmentMonitor()

    # Create stream processor
    stream_processor = StreamProcessor(
        imu_handler=imu,
        biometric_processor=biometric,
        environment_monitor=environment,
        output_interval=10.0  # Output every 10 seconds for demo
    )

    # Start processing
    processing_task = asyncio.create_task(stream_processor.start_processing())

    # Let it run for 15 seconds
    await asyncio.sleep(15.0)

    # Get latest output
    latest = stream_processor.get_latest_output()
    if latest:
        logger.info("Latest stream output", **latest)

    # Stop processing
    await stream_processor.stop_processing()

    try:
        await asyncio.wait_for(processing_task, timeout=2.0)
    except asyncio.TimeoutError:
        pass

    logger.info("Example 2 completed")


async def example_feature_extraction():
    """Example of feature extraction"""
    logger = get_trace_logger("example")

    logger.info("=" * 60)
    logger.info("Example 3: Feature Extraction")
    logger.info("=" * 60)

    # Create feature extractor
    extractor = FeatureExtractor()

    # Create sample signal data (simulating heart rate over time)
    import numpy as np
    signal_data = [60 + 5 * np.sin(i/10) + np.random.normal(0, 2) for i in range(100)]

    # Extract time-domain features
    time_features = extractor.extract_time_domain_features(signal_data)
    logger.info("Time-domain features", **time_features)

    # Extract frequency-domain features
    freq_features = extractor.extract_frequency_domain_features(signal_data, sampling_rate=1.0)
    logger.info("Frequency-domain features", **freq_features)

    # Detect anomalies
    anomalies = extractor.detect_anomalies(signal_data)
    logger.info("Anomaly detection results", **anomalies)

    logger.info("Example 3 completed")


async def example_sync_engine():
    """Example of data synchronization"""
    logger = get_trace_logger("example")

    logger.info("=" * 60)
    logger.info("Example 4: Data Synchronization")
    logger.info("=" * 60)

    # Create sync engine
    sync_engine = SyncEngine(sync_window=1.0)

    import time

    # Simulate sensor data with slightly different timestamps
    sensor_data = {
        "imu": (time.time(), {"activity": 0.6}),
        "biometric": (time.time() + 0.1, {"hr": 72}),
        "environment": (time.time() + 0.2, {"light": 500})
    }

    # Align timestamps
    aligned = sync_engine.align_timestamps(sensor_data)
    logger.info("Aligned sensor data", **aligned)

    # Calculate sync quality
    quality = sync_engine.calculate_sync_quality(aligned)
    logger.info("Synchronization quality", quality=quality)

    logger.info("Example 4 completed")


async def example_storage():
    """Example of storage usage"""
    logger = get_trace_logger("example")

    logger.info("=" * 60)
    logger.info("Example 5: Storage Systems")
    logger.info("=" * 60)

    # InfluxDB example
    influx = InfluxDBClient()
    influx.connect()

    # Write sensor data
    success = influx.write_sensor_data(
        measurement="test_data",
        tags={"sensor": "imu", "location": "wrist"},
        fields={"value": 1.23, "quality": 0.95},
        timestamp=datetime.now()
    )
    logger.info("InfluxDB write", success=success)

    influx.disconnect()

    # Redis example
    redis = RedisCache()
    redis.connect()

    # Cache feature vector
    features = {
        "activity_level": 0.65,
        "hrv_rmssd": 45.2,
        "stress_score": 0.3
    }

    success = redis.cache_feature_vector("user_123", features)
    logger.info("Redis cache", success=success)

    # Get cached features
    cached = redis.get_cached_features("user_123")
    logger.info("Redis retrieve", cached=cached)

    redis.disconnect()

    logger.info("Example 5 completed")


async def main():
    """Run all examples"""
    logger = get_trace_logger("example")

    logger.info("=" * 60)
    logger.info("DayPilot Perception Core - Example Usage")
    logger.info("=" * 60)

    # Run examples sequentially
    await example_sensor_usage()
    await asyncio.sleep(1)

    await example_pipeline_usage()
    await asyncio.sleep(1)

    await example_feature_extraction()
    await asyncio.sleep(1)

    await example_sync_engine()
    await asyncio.sleep(1)

    await example_storage()

    logger.info("=" * 60)
    logger.info("All examples completed!")
    logger.info("Check the trace/ directory for detailed logs")
    logger.info("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
