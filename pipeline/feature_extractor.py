"""
Feature Extractor - Intelligent Feature Engineering
Extracts time-domain and frequency-domain features from physiological signals
Calculates rhythm stability indices and recovery indicators
"""
import time
from typing import Dict, List, Any, Optional
import numpy as np
from scipy import signal as scipy_signal
from scipy import stats

from utils.trace_logger import get_trace_logger


class FeatureExtractor:
    """
    Intelligent feature engineering for biomedical signals.
    Extracts meaningful features from raw sensor data for rhythm analysis.
    """

    def __init__(self):
        """Initialize Feature Extractor"""
        self.logger = get_trace_logger("feature_extractor")
        self.total_extractions = 0

        self.logger.info("Feature Extractor initialized")

    def extract_time_domain_features(self, signal_data: List[float]) -> Dict[str, float]:
        """
        Extract time-domain features from a signal.

        Args:
            signal_data: List of signal values

        Returns:
            Dictionary of time-domain features
        """
        if not signal_data or len(signal_data) < 2:
            self.logger.warning("Insufficient data for time-domain extraction")
            return {}

        start_time = time.time()

        signal_array = np.array(signal_data)

        # Basic statistics
        mean_val = np.mean(signal_array)
        std_val = np.std(signal_array)
        median_val = np.median(signal_array)
        min_val = np.min(signal_array)
        max_val = np.max(signal_array)
        range_val = max_val - min_val

        # Quartiles
        q25, q75 = np.percentile(signal_array, [25, 75])
        iqr = q75 - q25

        # Distribution features
        skewness = stats.skew(signal_array)
        kurtosis = stats.kurtosis(signal_array)

        # Variability features
        diff = np.diff(signal_array)
        mean_diff = np.mean(np.abs(diff))
        rms = np.sqrt(np.mean(signal_array**2))

        features = {
            "mean": float(mean_val),
            "std": float(std_val),
            "median": float(median_val),
            "min": float(min_val),
            "max": float(max_val),
            "range": float(range_val),
            "iqr": float(iqr),
            "skewness": float(skewness),
            "kurtosis": float(kurtosis),
            "mean_absolute_diff": float(mean_diff),
            "rms": float(rms)
        }

        duration = (time.time() - start_time) * 1000
        self.logger.log_performance("time_domain_extraction", duration)

        return features

    def extract_frequency_domain_features(
        self,
        signal_data: List[float],
        sampling_rate: float
    ) -> Dict[str, float]:
        """
        Extract frequency-domain features using FFT.

        Args:
            signal_data: List of signal values
            sampling_rate: Sampling rate in Hz

        Returns:
            Dictionary of frequency-domain features
        """
        if not signal_data or len(signal_data) < 10:
            self.logger.warning("Insufficient data for frequency-domain extraction")
            return {}

        start_time = time.time()

        signal_array = np.array(signal_data)

        # Compute FFT
        fft_vals = np.fft.fft(signal_array)
        fft_freq = np.fft.fftfreq(len(signal_array), 1/sampling_rate)

        # Only positive frequencies
        positive_freq_idx = fft_freq > 0
        fft_freq = fft_freq[positive_freq_idx]
        fft_magnitude = np.abs(fft_vals[positive_freq_idx])

        # Power spectral density
        psd = fft_magnitude ** 2

        # Dominant frequency
        dominant_freq_idx = np.argmax(psd)
        dominant_freq = fft_freq[dominant_freq_idx]

        # Spectral energy
        spectral_energy = np.sum(psd)

        # Spectral entropy
        psd_norm = psd / np.sum(psd)
        spectral_entropy = -np.sum(psd_norm * np.log2(psd_norm + 1e-12))

        # Frequency bands power (for circadian analysis)
        # Ultra-low: 0-0.003 Hz (24h cycle)
        # Very-low: 0.003-0.04 Hz (6.25-83.3 min)
        # Low: 0.04-0.15 Hz (6.67-25 sec)
        ulv_power = np.sum(psd[(fft_freq >= 0) & (fft_freq < 0.003)])
        vlf_power = np.sum(psd[(fft_freq >= 0.003) & (fft_freq < 0.04)])
        lf_power = np.sum(psd[(fft_freq >= 0.04) & (fft_freq < 0.15)])
        hf_power = np.sum(psd[fft_freq >= 0.15])

        features = {
            "dominant_frequency": float(dominant_freq),
            "spectral_energy": float(spectral_energy),
            "spectral_entropy": float(spectral_entropy),
            "ultra_low_freq_power": float(ulv_power),
            "very_low_freq_power": float(vlf_power),
            "low_freq_power": float(lf_power),
            "high_freq_power": float(hf_power),
            "lf_hf_ratio": float(lf_power / (hf_power + 1e-12))
        }

        duration = (time.time() - start_time) * 1000
        self.logger.log_performance("frequency_domain_extraction", duration)

        return features

    def calculate_rhythm_stability(
        self,
        signal_data: List[float],
        period_hours: float = 24.0
    ) -> Dict[str, float]:
        """
        Calculate rhythm stability indices for circadian analysis.

        Args:
            signal_data: Time series signal data
            period_hours: Expected rhythm period in hours (default: 24h circadian)

        Returns:
            Dictionary of rhythm stability metrics
        """
        if not signal_data or len(signal_data) < 48:  # Need at least 2 cycles
            self.logger.warning("Insufficient data for rhythm stability calculation")
            return {}

        start_time = time.time()

        signal_array = np.array(signal_data)

        # Detrend signal
        detrended = scipy_signal.detrend(signal_array)

        # Autocorrelation for periodicity detection
        autocorr = np.correlate(detrended, detrended, mode='full')
        autocorr = autocorr[len(autocorr)//2:]
        autocorr = autocorr / autocorr[0]  # Normalize

        # Find peaks in autocorrelation (indicates periodicity)
        peaks, _ = scipy_signal.find_peaks(autocorr, height=0.3)

        # Rhythm strength (max autocorrelation at expected period)
        expected_lag = int(period_hours)  # Assuming hourly sampling
        if expected_lag < len(autocorr):
            rhythm_strength = autocorr[expected_lag]
        else:
            rhythm_strength = 0.0

        # Periodicity score (how regular the rhythm is)
        if len(peaks) > 1:
            peak_intervals = np.diff(peaks)
            periodicity_score = 1.0 / (1.0 + np.std(peak_intervals))
        else:
            periodicity_score = 0.0

        # Amplitude variation (consistency of rhythm amplitude)
        if len(signal_array) >= 24:
            # Split into cycles and measure amplitude variation
            cycle_length = 24
            num_cycles = len(signal_array) // cycle_length
            amplitudes = []
            for i in range(num_cycles):
                cycle = signal_array[i*cycle_length:(i+1)*cycle_length]
                amplitudes.append(np.max(cycle) - np.min(cycle))

            amplitude_cv = np.std(amplitudes) / (np.mean(amplitudes) + 1e-12)
        else:
            amplitude_cv = 0.0

        features = {
            "rhythm_strength": float(rhythm_strength),
            "periodicity_score": float(periodicity_score),
            "amplitude_variability": float(amplitude_cv),
            "rhythm_stability_index": float((rhythm_strength + periodicity_score) / 2)
        }

        duration = (time.time() - start_time) * 1000
        self.logger.log_performance("rhythm_stability_calculation", duration)

        return features

    def detect_anomalies(
        self,
        signal_data: List[float],
        threshold_std: float = 3.0
    ) -> Dict[str, Any]:
        """
        Detect anomalies and outliers in biological signals.

        Args:
            signal_data: Signal data to analyze
            threshold_std: Number of standard deviations for outlier detection

        Returns:
            Dictionary with anomaly detection results
        """
        if not signal_data or len(signal_data) < 10:
            self.logger.warning("Insufficient data for anomaly detection")
            return {}

        start_time = time.time()

        signal_array = np.array(signal_data)

        # Z-score based outlier detection
        mean = np.mean(signal_array)
        std = np.std(signal_array)

        z_scores = np.abs((signal_array - mean) / (std + 1e-12))
        outliers = z_scores > threshold_std

        num_outliers = np.sum(outliers)
        outlier_ratio = num_outliers / len(signal_array)

        # Moving average for trend detection
        window_size = min(10, len(signal_array) // 2)
        if window_size > 1:
            moving_avg = np.convolve(signal_array, np.ones(window_size)/window_size, mode='valid')
            trend = np.polyfit(range(len(moving_avg)), moving_avg, 1)[0]
        else:
            trend = 0.0

        results = {
            "num_outliers": int(num_outliers),
            "outlier_ratio": float(outlier_ratio),
            "has_anomalies": bool(num_outliers > 0),
            "trend": float(trend),
            "data_quality": float(1.0 - outlier_ratio)
        }

        duration = (time.time() - start_time) * 1000
        self.logger.log_performance("anomaly_detection", duration)

        if num_outliers > 0:
            self.logger.warning(
                "Anomalies detected in signal",
                num_outliers=num_outliers,
                ratio=outlier_ratio
            )

        return results

    def extract_recovery_indicators(self, features: Dict[str, Any]) -> Dict[str, float]:
        """
        Calculate recovery indicators from extracted features.

        Args:
            features: Dictionary of extracted features

        Returns:
            Dictionary of recovery indicators
        """
        start_time = time.time()

        # HRV-based recovery (high HRV = good recovery)
        hrv_rmssd = features.get("hrv_rmssd", 50)
        hrv_recovery = min(1.0, hrv_rmssd / 100)

        # Stress-based recovery (low stress = good recovery)
        stress_score = features.get("stress_score", 0.5)
        stress_recovery = 1.0 - stress_score

        # Sleep quality based recovery
        sleep_score = features.get("sleep_environment_score", 0.7)

        # Activity-based recovery (balance between too much and too little)
        activity_level = features.get("activity_level", 0.5)
        activity_recovery = 1.0 - abs(activity_level - 0.4)  # Optimal around 0.4

        # Overall recovery score
        overall_recovery = (
            hrv_recovery * 0.35 +
            stress_recovery * 0.25 +
            sleep_score * 0.25 +
            activity_recovery * 0.15
        )

        indicators = {
            "hrv_recovery_score": float(hrv_recovery),
            "stress_recovery_score": float(stress_recovery),
            "sleep_recovery_score": float(sleep_score),
            "activity_recovery_score": float(activity_recovery),
            "overall_recovery_score": float(overall_recovery)
        }

        duration = (time.time() - start_time) * 1000
        self.logger.log_performance("recovery_indicators", duration)
        self.logger.log_data("recovery_indicators", indicators)

        return indicators

    def extract_comprehensive_features(
        self,
        raw_features: Dict[str, Any],
        signal_history: Optional[Dict[str, List[float]]] = None
    ) -> Dict[str, Any]:
        """
        Extract comprehensive feature set from raw sensor features.

        Args:
            raw_features: Raw features from sensors
            signal_history: Optional historical signal data for advanced features

        Returns:
            Comprehensive feature dictionary
        """
        start_time = time.time()

        self.logger.info("Extracting comprehensive features")

        comprehensive = raw_features.copy()

        # Add recovery indicators
        recovery = self.extract_recovery_indicators(raw_features)
        comprehensive.update(recovery)

        # If we have signal history, extract advanced features
        if signal_history:
            for signal_name, signal_data in signal_history.items():
                if len(signal_data) >= 10:
                    # Anomaly detection
                    anomalies = self.detect_anomalies(signal_data)
                    for key, val in anomalies.items():
                        comprehensive[f"{signal_name}_{key}"] = val

                    # For long enough signals, calculate rhythm stability
                    if len(signal_data) >= 48:
                        rhythm = self.calculate_rhythm_stability(signal_data)
                        for key, val in rhythm.items():
                            comprehensive[f"{signal_name}_{key}"] = val

        self.total_extractions += 1

        duration = (time.time() - start_time) * 1000
        self.logger.log_performance("comprehensive_extraction", duration)
        self.logger.log_data("comprehensive_features", comprehensive)

        return comprehensive

    def get_status(self) -> Dict[str, Any]:
        """
        Get current status of feature extractor.

        Returns:
            Status dictionary
        """
        return {
            "total_extractions": self.total_extractions
        }
