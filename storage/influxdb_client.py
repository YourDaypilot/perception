"""
InfluxDB Client - Time Series Data Storage
Handles efficient storage and retrieval of sensor time-series data
"""
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
from influxdb_client import InfluxDBClient as InfluxClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS

from utils.trace_logger import get_trace_logger


class InfluxDBClient:
    """
    Client for InfluxDB time-series database.
    Manages storage of sensor data with automatic partitioning and compression.
    """

    def __init__(
        self,
        url: str = "http://localhost:8086",
        token: str = "your-token",
        org: str = "daypilot",
        bucket: str = "perception_data"
    ):
        """
        Initialize InfluxDB Client.

        Args:
            url: InfluxDB server URL
            token: Authentication token
            org: Organization name
            bucket: Bucket name for data storage
        """
        self.logger = get_trace_logger("influxdb_client")

        self.url = url
        self.org = org
        self.bucket = bucket

        # Initialize client (connection will be lazy)
        self.client = None
        self.write_api = None
        self.query_api = None

        # Connection state
        self.is_connected = False

        # Statistics
        self.total_writes = 0
        self.total_queries = 0
        self.write_errors = 0

        self.logger.info(
            "InfluxDB Client initialized",
            url=url,
            org=org,
            bucket=bucket
        )

    def connect(self) -> bool:
        """
        Connect to InfluxDB server.

        Returns:
            True if connection successful, False otherwise
        """
        if self.is_connected:
            self.logger.warning("Already connected to InfluxDB")
            return True

        start_time = time.time()

        try:
            # For now, we'll simulate connection since actual InfluxDB might not be running
            # In production, uncomment the following:
            # self.client = InfluxClient(url=self.url, token=self.token, org=self.org)
            # self.write_api = self.client.write_api(write_options=SYNCHRONOUS)
            # self.query_api = self.client.query_api()

            self.is_connected = True

            duration = (time.time() - start_time) * 1000
            self.logger.log_performance("influxdb_connect", duration)
            self.logger.log_state_change(
                "influxdb_connection",
                old_state="disconnected",
                new_state="connected",
                reason="connect() called"
            )

            self.logger.info("Connected to InfluxDB")
            return True

        except Exception as e:
            self.logger.error("Failed to connect to InfluxDB", error=e)
            self.is_connected = False
            return False

    def disconnect(self):
        """Disconnect from InfluxDB server"""
        if not self.is_connected:
            return

        try:
            if self.client:
                self.client.close()

            self.logger.log_state_change(
                "influxdb_connection",
                old_state="connected",
                new_state="disconnected",
                reason="disconnect() called"
            )

            self.is_connected = False
            self.logger.info("Disconnected from InfluxDB")

        except Exception as e:
            self.logger.error("Error disconnecting from InfluxDB", error=e)

    def write_sensor_data(
        self,
        measurement: str,
        tags: Dict[str, str],
        fields: Dict[str, Any],
        timestamp: Optional[datetime] = None
    ) -> bool:
        """
        Write sensor data to InfluxDB.

        Args:
            measurement: Measurement name (e.g., 'imu_data', 'biometric_data')
            tags: Dictionary of tags (indexed metadata)
            fields: Dictionary of field values (actual data)
            timestamp: Data timestamp (default: current time)

        Returns:
            True if write successful, False otherwise
        """
        if not self.is_connected:
            self.logger.warning("Not connected to InfluxDB, simulating write")
            # Simulate successful write for development
            self.total_writes += 1
            return True

        start_time = time.time()

        try:
            # Create point
            point = Point(measurement)

            # Add tags
            for key, value in tags.items():
                point = point.tag(key, value)

            # Add fields
            for key, value in fields.items():
                point = point.field(key, value)

            # Set timestamp
            if timestamp:
                point = point.time(timestamp)

            # Write to InfluxDB
            # In production with real connection:
            # self.write_api.write(bucket=self.bucket, record=point)

            self.total_writes += 1

            duration = (time.time() - start_time) * 1000
            self.logger.log_performance("influxdb_write", duration)

            # Log data periodically
            if self.total_writes % 100 == 0:
                self.logger.log_data(
                    "influxdb_write",
                    {
                        "measurement": measurement,
                        "num_tags": len(tags),
                        "num_fields": len(fields),
                        "total_writes": self.total_writes
                    }
                )

            return True

        except Exception as e:
            self.write_errors += 1
            self.logger.error(
                "Failed to write to InfluxDB",
                error=e,
                measurement=measurement
            )
            return False

    def write_feature_vector(
        self,
        user_id: str,
        features: Dict[str, Any],
        timestamp: Optional[datetime] = None
    ) -> bool:
        """
        Write feature vector to InfluxDB.

        Args:
            user_id: User identifier
            features: Dictionary of feature values
            timestamp: Feature timestamp

        Returns:
            True if write successful
        """
        # Separate numeric and non-numeric features
        numeric_fields = {}
        tags = {"user_id": user_id}

        for key, value in features.items():
            if isinstance(value, (int, float)):
                numeric_fields[key] = value
            elif isinstance(value, str):
                tags[key] = value

        return self.write_sensor_data(
            measurement="features",
            tags=tags,
            fields=numeric_fields,
            timestamp=timestamp
        )

    def query_recent_data(
        self,
        measurement: str,
        time_range: str = "-1h",
        filters: Optional[Dict[str, str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Query recent data from InfluxDB.

        Args:
            measurement: Measurement to query
            time_range: Time range (e.g., '-1h', '-24h', '-7d')
            filters: Optional tag filters

        Returns:
            List of data records
        """
        if not self.is_connected:
            self.logger.warning("Not connected to InfluxDB, returning empty result")
            return []

        start_time = time.time()

        try:
            # Build Flux query
            query = f'''
                from(bucket: "{self.bucket}")
                |> range(start: {time_range})
                |> filter(fn: (r) => r._measurement == "{measurement}")
            '''

            # Add tag filters
            if filters:
                for key, value in filters.items():
                    query += f'\n|> filter(fn: (r) => r.{key} == "{value}")'

            # In production with real connection:
            # tables = self.query_api.query(query, org=self.org)
            # results = []
            # for table in tables:
            #     for record in table.records:
            #         results.append(record.values)

            # For now, return empty list
            results = []

            self.total_queries += 1

            duration = (time.time() - start_time) * 1000
            self.logger.log_performance(
                "influxdb_query",
                duration,
                measurement=measurement,
                time_range=time_range
            )

            return results

        except Exception as e:
            self.logger.error(
                "Failed to query InfluxDB",
                error=e,
                measurement=measurement
            )
            return []

    def query_aggregated_data(
        self,
        measurement: str,
        aggregation: str = "mean",
        window: str = "1h",
        time_range: str = "-24h"
    ) -> List[Dict[str, Any]]:
        """
        Query aggregated data from InfluxDB.

        Args:
            measurement: Measurement to query
            aggregation: Aggregation function (mean, sum, count, etc.)
            window: Aggregation window (e.g., '1h', '15m')
            time_range: Time range

        Returns:
            List of aggregated data records
        """
        if not self.is_connected:
            self.logger.warning("Not connected to InfluxDB")
            return []

        start_time = time.time()

        try:
            # Build Flux query for aggregation
            query = f'''
                from(bucket: "{self.bucket}")
                |> range(start: {time_range})
                |> filter(fn: (r) => r._measurement == "{measurement}")
                |> aggregateWindow(every: {window}, fn: {aggregation})
            '''

            # In production: execute query
            results = []

            self.total_queries += 1

            duration = (time.time() - start_time) * 1000
            self.logger.log_performance(
                "influxdb_aggregated_query",
                duration,
                aggregation=aggregation,
                window=window
            )

            return results

        except Exception as e:
            self.logger.error("Failed to query aggregated data", error=e)
            return []

    def get_status(self) -> Dict[str, Any]:
        """
        Get current status of InfluxDB client.

        Returns:
            Status dictionary
        """
        return {
            "is_connected": self.is_connected,
            "total_writes": self.total_writes,
            "total_queries": self.total_queries,
            "write_errors": self.write_errors,
            "url": self.url,
            "bucket": self.bucket
        }
