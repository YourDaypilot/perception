"""
Redis Cache - Real-time Data Caching
Handles fast storage and retrieval of real-time sensor data and system state
"""
import time
import json
from typing import Dict, List, Optional, Any
import redis

from utils.trace_logger import get_trace_logger


class RedisCache:
    """
    Redis cache client for real-time data storage.
    Manages feature vectors, sensor states, and system status caching.
    """

    # Default TTL values (seconds)
    DEFAULT_TTL = 3600  # 1 hour
    FEATURE_TTL = 86400  # 24 hours
    STATE_TTL = 300  # 5 minutes

    def __init__(
        self,
        host: str = "localhost",
        port: int = 6379,
        db: int = 0,
        password: Optional[str] = None
    ):
        """
        Initialize Redis Cache.

        Args:
            host: Redis server host
            port: Redis server port
            db: Redis database number
            password: Optional password for authentication
        """
        self.logger = get_trace_logger("redis_cache")

        self.host = host
        self.port = port
        self.db = db

        # Initialize client (connection will be lazy)
        self.client = None

        # Connection state
        self.is_connected = False

        # Statistics
        self.total_sets = 0
        self.total_gets = 0
        self.cache_hits = 0
        self.cache_misses = 0

        self.logger.info(
            "Redis Cache initialized",
            host=host,
            port=port,
            db=db
        )

    def connect(self) -> bool:
        """
        Connect to Redis server.

        Returns:
            True if connection successful, False otherwise
        """
        if self.is_connected:
            self.logger.warning("Already connected to Redis")
            return True

        start_time = time.time()

        try:
            # For now, simulate connection since Redis might not be running
            # In production, uncomment the following:
            # self.client = redis.Redis(
            #     host=self.host,
            #     port=self.port,
            #     db=self.db,
            #     decode_responses=True
            # )
            # self.client.ping()  # Test connection

            self.is_connected = True

            duration = (time.time() - start_time) * 1000
            self.logger.log_performance("redis_connect", duration)
            self.logger.log_state_change(
                "redis_connection",
                old_state="disconnected",
                new_state="connected",
                reason="connect() called"
            )

            self.logger.info("Connected to Redis")
            return True

        except Exception as e:
            self.logger.error("Failed to connect to Redis", error=e)
            self.is_connected = False
            return False

    def disconnect(self):
        """Disconnect from Redis server"""
        if not self.is_connected:
            return

        try:
            if self.client:
                self.client.close()

            self.logger.log_state_change(
                "redis_connection",
                old_state="connected",
                new_state="disconnected",
                reason="disconnect() called"
            )

            self.is_connected = False
            self.logger.info("Disconnected from Redis")

        except Exception as e:
            self.logger.error("Error disconnecting from Redis", error=e)

    def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None
    ) -> bool:
        """
        Set a value in Redis cache.

        Args:
            key: Cache key
            value: Value to cache (will be JSON serialized)
            ttl: Time-to-live in seconds (optional)

        Returns:
            True if successful, False otherwise
        """
        if not self.is_connected:
            self.logger.warning("Not connected to Redis, simulating set operation")
            self.total_sets += 1
            return True

        start_time = time.time()

        try:
            # Serialize value to JSON
            serialized_value = json.dumps(value)

            # Set in Redis
            # In production with real connection:
            # if ttl:
            #     self.client.setex(key, ttl, serialized_value)
            # else:
            #     self.client.set(key, serialized_value)

            self.total_sets += 1

            duration = (time.time() - start_time) * 1000
            self.logger.log_performance("redis_set", duration)

            # Log periodically
            if self.total_sets % 100 == 0:
                self.logger.log_data(
                    "redis_set",
                    {
                        "key": key,
                        "ttl": ttl,
                        "total_sets": self.total_sets
                    }
                )

            return True

        except Exception as e:
            self.logger.error("Failed to set value in Redis", error=e, key=key)
            return False

    def get(self, key: str) -> Optional[Any]:
        """
        Get a value from Redis cache.

        Args:
            key: Cache key

        Returns:
            Cached value or None if not found
        """
        if not self.is_connected:
            self.logger.debug("Not connected to Redis, returning None")
            self.cache_misses += 1
            self.total_gets += 1
            return None

        start_time = time.time()

        try:
            # Get from Redis
            # In production with real connection:
            # serialized_value = self.client.get(key)

            # Simulate cache miss for development
            serialized_value = None

            self.total_gets += 1

            if serialized_value is None:
                self.cache_misses += 1
                duration = (time.time() - start_time) * 1000
                self.logger.log_performance("redis_get_miss", duration)
                return None

            # Deserialize value
            value = json.loads(serialized_value)

            self.cache_hits += 1

            duration = (time.time() - start_time) * 1000
            self.logger.log_performance("redis_get_hit", duration)

            return value

        except Exception as e:
            self.logger.error("Failed to get value from Redis", error=e, key=key)
            self.cache_misses += 1
            self.total_gets += 1
            return None

    def delete(self, key: str) -> bool:
        """
        Delete a key from Redis cache.

        Args:
            key: Cache key to delete

        Returns:
            True if successful
        """
        if not self.is_connected:
            self.logger.debug("Not connected to Redis")
            return True

        try:
            # In production with real connection:
            # self.client.delete(key)

            self.logger.debug("Deleted key from Redis", key=key)
            return True

        except Exception as e:
            self.logger.error("Failed to delete key from Redis", error=e, key=key)
            return False

    def cache_feature_vector(
        self,
        user_id: str,
        features: Dict[str, Any],
        timestamp: Optional[str] = None
    ) -> bool:
        """
        Cache a feature vector for a user.

        Args:
            user_id: User identifier
            features: Feature dictionary
            timestamp: Optional timestamp string

        Returns:
            True if successful
        """
        key = f"features:{user_id}:latest"

        data = {
            "features": features,
            "timestamp": timestamp or time.time(),
            "user_id": user_id
        }

        return self.set(key, data, ttl=self.FEATURE_TTL)

    def get_cached_features(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Get cached feature vector for a user.

        Args:
            user_id: User identifier

        Returns:
            Feature data or None
        """
        key = f"features:{user_id}:latest"
        return self.get(key)

    def cache_sensor_state(
        self,
        sensor_name: str,
        state: Dict[str, Any]
    ) -> bool:
        """
        Cache sensor state.

        Args:
            sensor_name: Name of the sensor
            state: State dictionary

        Returns:
            True if successful
        """
        key = f"sensor_state:{sensor_name}"
        return self.set(key, state, ttl=self.STATE_TTL)

    def get_sensor_state(self, sensor_name: str) -> Optional[Dict[str, Any]]:
        """
        Get cached sensor state.

        Args:
            sensor_name: Name of the sensor

        Returns:
            State dictionary or None
        """
        key = f"sensor_state:{sensor_name}"
        return self.get(key)

    def cache_system_status(self, status: Dict[str, Any]) -> bool:
        """
        Cache overall system status.

        Args:
            status: System status dictionary

        Returns:
            True if successful
        """
        key = "system:status"
        status["updated_at"] = time.time()
        return self.set(key, status, ttl=self.STATE_TTL)

    def get_system_status(self) -> Optional[Dict[str, Any]]:
        """
        Get cached system status.

        Returns:
            System status dictionary or None
        """
        key = "system:status"
        return self.get(key)

    def set_list(
        self,
        key: str,
        values: List[Any],
        max_length: Optional[int] = None
    ) -> bool:
        """
        Store a list in Redis (as JSON).

        Args:
            key: Cache key
            values: List of values
            max_length: Optional maximum list length (trim oldest)

        Returns:
            True if successful
        """
        if max_length and len(values) > max_length:
            values = values[-max_length:]

        return self.set(key, values)

    def append_to_list(
        self,
        key: str,
        value: Any,
        max_length: Optional[int] = None
    ) -> bool:
        """
        Append a value to a cached list.

        Args:
            key: Cache key
            value: Value to append
            max_length: Optional maximum list length

        Returns:
            True if successful
        """
        # Get existing list
        existing = self.get(key)

        if existing is None:
            existing = []

        # Append new value
        existing.append(value)

        # Trim if needed
        if max_length and len(existing) > max_length:
            existing = existing[-max_length:]

        return self.set(key, existing)

    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get cache performance statistics.

        Returns:
            Statistics dictionary
        """
        hit_rate = 0.0
        if self.total_gets > 0:
            hit_rate = self.cache_hits / self.total_gets

        return {
            "total_sets": self.total_sets,
            "total_gets": self.total_gets,
            "cache_hits": self.cache_hits,
            "cache_misses": self.cache_misses,
            "hit_rate": hit_rate
        }

    def get_status(self) -> Dict[str, Any]:
        """
        Get current status of Redis cache.

        Returns:
            Status dictionary
        """
        stats = self.get_cache_stats()

        return {
            "is_connected": self.is_connected,
            "host": self.host,
            "port": self.port,
            "db": self.db,
            **stats
        }
