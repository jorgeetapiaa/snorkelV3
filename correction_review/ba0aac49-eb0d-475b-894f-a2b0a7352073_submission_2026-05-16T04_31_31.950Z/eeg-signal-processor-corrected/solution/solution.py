#!/usr/bin/env python3
"""EEG Signal Processor - Spectral Analysis & Coherence

Reference implementation for Harbor task.
"""

import argparse
import json
import os
from typing import List, Tuple, Dict, Any, Optional

import numpy as np
import pandas as pd
import pywt
from scipy import signal
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


# Constants
BANDS = {
    'delta': (0.5, 4.0),
    'theta': (4.0, 8.0),
    'alpha': (8.0, 13.0),
    'beta': (13.0, 30.0),
    'gamma': (30.0, 50.0)
}


def denoise_signal(sig: np.ndarray, wavelet: str = 'db4', level: int = 5) -> np.ndarray:
    """Apply wavelet denoising using Daubechies 4 with soft thresholding."""
    coeffs = pywt.wavedec(sig, wavelet, level=level)

    # Universal threshold (VisuShrink)
    detail_coeffs = coeffs[-level]
    sigma = np.median(np.abs(detail_coeffs)) / 0.6745
    uthresh = sigma * np.sqrt(2 * np.log(len(sig)))

    # Apply soft thresholding to detail coefficients
    coeffs = list(coeffs)
    coeffs[1:] = [pywt.threshold(c, uthresh, mode='soft') for c in coeffs[1:]]

    # Reconstruct signal
    denoised = pywt.waverec(coeffs, wavelet)

    # Handle potential length mismatch
    if len(denoised) > len(sig):
        denoised = denoised[:len(sig)]
    elif len(denoised) < len(sig):
        denoised = np.pad(denoised, (0, len(sig) - len(denoised)), 'constant')

    return denoised


def design_bandpass(lowcut: float, highcut: float, fs: float, order: int = 4) -> Tuple[np.ndarray, np.ndarray]:
    """Design Butterworth bandpass filter."""
    nyq = 0.5 * fs
    low = lowcut / nyq
    high = highcut / nyq
    b, a = signal.butter(order, [low, high], btype='band')
    return b, a


def apply_filter(sig: np.ndarray, b: np.ndarray, a: np.ndarray) -> np.ndarray:
    """Apply zero-phase bandpass filter."""
    return signal.filtfilt(b, a, sig)


def compute_welch_psd(sig: np.ndarray, fs: int = 500) -> Tuple[np.ndarray, np.ndarray]:
    """Compute power spectral density using Welch's method."""
    freqs, psd = signal.welch(
        sig,
        fs=fs,
        window='hann',
        nperseg=256,
        noverlap=128
    )
    return freqs, psd


def find_dominant_peak(freqs: np.ndarray, psd: np.ndarray, band_range: Tuple[float, float]) -> Tuple[Optional[float], Optional[float]]:
    """Find dominant peak within frequency band."""
    low, high = band_range
    mask = (freqs >= low) & (freqs <= high)
    band_freqs = freqs[mask]
    band_psd = psd[mask]

    if len(band_psd) == 0:
        return None, None

    idx = np.argmax(band_psd)
    peak_freq = band_freqs[idx]
    peak_power = band_psd[idx]

    return peak_freq, peak_power


def compute_band_power(freqs: np.ndarray, psd: np.ndarray, band_range: Tuple[float, float]) -> float:
    """Compute total power in frequency band."""
    low, high = band_range
    mask = (freqs >= low) & (freqs <= high)
    band_psd = psd[mask]
    band_power = np.sum(band_psd)
    return band_power


def compute_coherence(sig1: np.ndarray, sig2: np.ndarray, fs: int = 500) -> Tuple[np.ndarray, np.ndarray]:
    """Compute magnitude-squared coherence between two signals."""
    freqs, coh = signal.coherence(
        sig1, sig2,
        fs=fs,
        window='hann',
        nperseg=256,
        noverlap=128
    )
    return freqs, coh


def find_coherence_maximum(freqs: np.ndarray, coh: np.ndarray, band_range: Tuple[float, float]) -> Tuple[Optional[float], Optional[float]]:
    """Find maximum coherence within frequency band."""
    low, high = band_range
    mask = (freqs >= low) & (freqs <= high)
    band_freqs = freqs[mask]
    band_coh = coh[mask]

    if len(band_coh) == 0:
        return None, None

    idx = np.argmax(band_coh)
    max_coh = band_coh[idx]
    freq_at_max = band_freqs[idx]

    return max_coh, freq_at_max


def plot_spectrogram(freqs: np.ndarray, psd: np.ndarray,
                    channel: str, band: str, band_range: Tuple[float, float],
                    peak_freq: Optional[float], peak_power: Optional[float],
                    output_path: str) -> None:
    """Generate and save spectrogram plot."""
    # Convert PSD to dB
    psd_db = 10 * np.log10(psd + 1e-12)  # Add small value to avoid log(0)
    peak_power_db = 10 * np.log10(peak_power + 1e-12) if peak_power else None

    # Create figure
    fig, ax = plt.subplots(figsize=(8, 6))

    # Plot PSD
    ax.plot(freqs, psd_db, 'b-', linewidth=1, label='PSD')

    # Highlight frequency band
    low, high = band_range
    ax.axvspan(low, high, alpha=0.2, color='green', label=f'{band} band')

    # Mark dominant peak
    if peak_freq is not None and peak_power_db is not None:
        ax.plot(peak_freq, peak_power_db, 'ro', markersize=8,
                label=f'Peak: {peak_freq:.1f} Hz')

    # Formatting
    ax.set_xlabel('Frequency (Hz)', fontsize=12)
    ax.set_ylabel('Power Spectral Density (dB)', fontsize=12)
    ax.set_title(f'{channel} {band} band Power Spectral Density', fontsize=14)
    ax.grid(True, alpha=0.3)
    ax.legend()

    # Set x-axis limits
    ax.set_xlim(0, 50)

    # Save figure
    plt.savefig(output_path, dpi=100, bbox_inches='tight')
    plt.close()


def main() -> None:
    """Main processing pipeline."""
    parser = argparse.ArgumentParser(
        description='Process multichannel EEG data for spectral analysis'
    )
    parser.add_argument('csv_file', help='Path to EEG CSV file')
    parser.add_argument('--bands', nargs='+',
                        choices=list(BANDS.keys()),
                        default=list(BANDS.keys()),
                        help='Frequency bands to process')
    parser.add_argument('--output-dir', default='/output',
                        help='Output directory')
    parser.add_argument('--fs', type=int, default=500,
                        help='Sampling rate (Hz)')

    args = parser.parse_args()

    # Load data
    df = pd.read_csv(args.csv_file)
    timestamps = df['timestamp'].values
    channels = [col for col in df.columns if col != 'timestamp']
    data = df[channels].values

    print(f"Loaded EEG data: {data.shape[0]} samples, {data.shape[1]} channels")

    # Denoise each channel
    print("Applying wavelet denoising...")
    denoised_data = np.zeros_like(data)
    for i in range(data.shape[1]):
        denoised_data[:, i] = denoise_signal(data[:, i])

    # Create output directories
    os.makedirs(args.output_dir, exist_ok=True)
    spectrograms_dir = os.path.join(args.output_dir, 'spectrograms')
    os.makedirs(spectrograms_dir, exist_ok=True)

    # Initialize output structures
    dominant_peaks: List[Dict[str, Any]] = []
    coherence_maxima: List[Dict[str, Any]] = []

    # Process each band
    for band in args.bands:
        print(f"Processing {band} band...")
        band_range = BANDS[band]

        # Design filter
        b, a = design_bandpass(band_range[0], band_range[1], args.fs)

        # Filter each channel
        filtered_data = np.zeros_like(denoised_data)
        for i in range(len(channels)):
            filtered_data[:, i] = apply_filter(denoised_data[:, i], b, a)

        # Find dominant peaks for each channel
        for i, ch in enumerate(channels):
            freqs, psd = compute_welch_psd(filtered_data[:, i], args.fs)
            peak_freq, peak_power = find_dominant_peak(freqs, psd, band_range)
            band_power = compute_band_power(freqs, psd, band_range)

            # Convert to dB
            peak_power_db = 10 * np.log10(peak_power + 1e-12) if peak_power else None
            band_power_db = 10 * np.log10(band_power + 1e-12) if band_power else None

            dominant_peaks.append({
                'channel': ch,
                'band': band,
                'peak_frequency_hz': round(peak_freq, 2) if peak_freq else None,
                'peak_power_db': round(peak_power_db, 2) if peak_power_db else None,
                'band_power_db': round(band_power_db, 2) if band_power_db else None
            })

            # Generate spectrogram
            output_path = os.path.join(spectrograms_dir, f'{ch}_{band}_spectrogram.png')
            plot_spectrogram(freqs, psd, ch, band, band_range,
                           peak_freq, peak_power, output_path)

        # Compute coherence for all channel pairs
        for i in range(len(channels)):
            for j in range(i + 1, len(channels)):
                ch1, ch2 = channels[i], channels[j]
                freqs, coh = compute_coherence(
                    filtered_data[:, i],
                    filtered_data[:, j],
                    args.fs
                )
                max_coh, freq_at_max = find_coherence_maximum(freqs, coh, band_range)

                if max_coh is not None:
                    coherence_maxima.append({
                        'channel_pair': sorted([ch1, ch2]),
                        'band': band,
                        'max_coherence': round(max_coh, 3),
                        'frequency_hz': round(freq_at_max, 2) if freq_at_max else None
                    })

    # Prepare output JSON
    output = {
        'sampling_rate': args.fs,
        'duration_seconds': round(float(timestamps[-1] - timestamps[0]), 2),
        'n_channels': len(channels),
        'n_samples': len(timestamps),
        'channels': channels,
        'bands': [
            {'name': band, 'range': [BANDS[band][0], BANDS[band][1]]}
            for band in args.bands
        ],
        'dominant_peaks': dominant_peaks,
        'coherence_maxima': coherence_maxima
    }

    # Save JSON summary
    json_path = os.path.join(args.output_dir, 'summary.json')
    with open(json_path, 'w') as f:
        json.dump(output, f, indent=2)

    print(f"\nResults saved to {args.output_dir}")
    print(f"- Summary: {json_path}")
    print(f"- Spectrograms: {spectrograms_dir}")
    print(f"  Generated {len(dominant_peaks)} spectrogram plots")


if __name__ == '__main__':
    main()
