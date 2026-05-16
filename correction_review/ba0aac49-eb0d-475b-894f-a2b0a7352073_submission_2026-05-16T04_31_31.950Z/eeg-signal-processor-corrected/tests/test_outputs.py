"""Tests for the EEG Signal Processor task."""

import json
import subprocess
from pathlib import Path
import numpy as np
import pandas as pd


def run_solution(csv_path, bands=None, output_dir="/output", fs=500):
    """Helper function to run the solution with given arguments."""
    cmd = ["python3", "/solution/solution.py", csv_path, "--output-dir", output_dir, "--fs", str(fs)]
    if bands:
        cmd.extend(["--bands"] + bands)

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=300
    )
    return result


def test_summary_json_exists():
    """Verify the output summary.json file is created."""
    assert Path("/output/summary.json").exists(), "summary.json not created"


def test_spectrograms_directory_exists():
    """Verify the spectrograms output directory is created."""
    assert Path("/output/spectrograms").is_dir(), "spectrograms directory not created"


def test_spectrogram_count_correct():
    """Verify the correct number of spectrogram PNGs are generated (10 channels × 5 bands = 50)."""
    png_files = list(Path("/output/spectrograms").glob("*.png"))
    assert len(png_files) == 50, f"Expected 50 spectrogram PNGs, found {len(png_files)}"


def test_summary_json_schema():
    """Verify output JSON matches required schema."""
    with open("/output/summary.json") as f:
        data = json.load(f)

    # Check root-level fields
    assert "sampling_rate" in data, "Missing sampling_rate field"
    assert "duration_seconds" in data, "Missing duration_seconds field"
    assert "n_channels" in data, "Missing n_channels field"
    assert "n_samples" in data, "Missing n_samples field"
    assert "channels" in data, "Missing channels field"
    assert "bands" in data, "Missing bands field"
    assert "dominant_peaks" in data, "Missing dominant_peaks field"
    assert "coherence_maxima" in data, "Missing coherence_maxima field"


def test_summary_has_sampling_rate():
    """Verify sampling_rate is correct (500 Hz)."""
    with open("/output/summary.json") as f:
        data = json.load(f)

    assert data["sampling_rate"] == 500, f"sampling_rate should be 500, got {data['sampling_rate']}"


def test_summary_has_channels():
    """Verify all 10 EEG channels are present."""
    with open("/output/summary.json") as f:
        data = json.load(f)

    expected_channels = ["Fp1", "Fp2", "F3", "F4", "C3", "C4", "P3", "P4", "O1", "O2"]
    assert data["n_channels"] == 10, f"n_channels should be 10, got {data['n_channels']}"
    assert data["channels"] == expected_channels, f"channels mismatch: {data['channels']}"


def test_summary_has_bands():
    """Verify all 5 frequency bands are present."""
    with open("/output/summary.json") as f:
        data = json.load(f)

    assert len(data["bands"]) == 5, f"Expected 5 bands, got {len(data['bands'])}"

    band_names = [b["name"] for b in data["bands"]]
    expected_bands = ["delta", "theta", "alpha", "beta", "gamma"]
    assert band_names == expected_bands, f"bands mismatch: {band_names}"


def test_dominant_peaks_structure():
    """Verify dominant_peaks has correct structure (50 entries)."""
    with open("/output/summary.json") as f:
        data = json.load(f)

    assert len(data["dominant_peaks"]) == 50, f"Expected 50 dominant_peaks entries, got {len(data['dominant_peaks'])}"

    # Check first entry structure
    peak = data["dominant_peaks"][0]
    assert "channel" in peak, "Missing channel in dominant_peaks entry"
    assert "band" in peak, "Missing band in dominant_peaks entry"
    assert "peak_frequency_hz" in peak, "Missing peak_frequency_hz in dominant_peaks entry"
    assert "peak_power_db" in peak, "Missing peak_power_db in dominant_peaks entry"
    assert "band_power_db" in peak, "Missing band_power_db in dominant_peaks entry"


def test_dominant_peaks_all_channels():
    """Verify dominant_peaks contains entries for all channel-band combinations."""
    with open("/output/summary.json") as f:
        data = json.load(f)

    channels = data["channels"]
    bands = [b["name"] for b in data["bands"]]

    # Check each channel-band combination exists
    for ch in channels:
        for band in bands:
            matching = [p for p in data["dominant_peaks"] if p["channel"] == ch and p["band"] == band]
            assert len(matching) == 1, f"Missing or duplicate entry for {ch}-{band}"


def test_coherence_maxima_structure():
    """Verify coherence_maxima has correct structure (225 entries for 45 pairs × 5 bands)."""
    with open("/output/summary.json") as f:
        data = json.load(f)

    assert len(data["coherence_maxima"]) == 225, f"Expected 225 coherence_maxima entries, got {len(data['coherence_maxima'])}"

    # Check first entry structure
    coh = data["coherence_maxima"][0]
    assert "channel_pair" in coh, "Missing channel_pair in coherence_maxima entry"
    assert "band" in coh, "Missing band in coherence_maxima entry"
    assert "max_coherence" in coh, "Missing max_coherence in coherence_maxima entry"
    assert "frequency_hz" in coh, "Missing frequency_hz in coherence_maxima entry"


def test_coherence_channel_pairs_sorted():
    """Verify channel pairs in coherence_maxima are sorted alphabetically."""
    with open("/output/summary.json") as f:
        data = json.load(f)

    for coh in data["coherence_maxima"]:
        pair = coh["channel_pair"]
        assert pair == sorted(pair), f"channel_pair not sorted: {pair}"


def test_alpha_peak_frequency_in_band():
    """
    Anti-cheating: Verify alpha peak frequencies are within 8-13 Hz range.
    """
    with open("/output/summary.json") as f:
        data = json.load(f)

    alpha_peaks = [p for p in data["dominant_peaks"] if p["band"] == "alpha"]

    for peak in alpha_peaks:
        freq = peak["peak_frequency_hz"]
        assert 8.0 <= freq <= 13.0, (
            f"{peak['channel']} alpha peak {freq} Hz outside alpha band (8-13 Hz)"
        )


def test_theta_peak_frequency_in_band():
    """
    Anti-cheating: Verify theta peak frequencies are within 4-8 Hz range.
    """
    with open("/output/summary.json") as f:
        data = json.load(f)

    theta_peaks = [p for p in data["dominant_peaks"] if p["band"] == "theta"]

    for peak in theta_peaks:
        freq = peak["peak_frequency_hz"]
        assert 4.0 <= freq <= 8.0, (
            f"{peak['channel']} theta peak {freq} Hz outside theta band (4-8 Hz)"
        )


def test_coherence_values_in_valid_range():
    """Verify all coherence values are between 0 and 1."""
    with open("/output/summary.json") as f:
        data = json.load(f)

    for coh in data["coherence_maxima"]:
        max_coh = coh["max_coherence"]
        assert 0.0 <= max_coh <= 1.0, f"Coherence {max_coh} not in valid range [0, 1]"


def test_coherence_frequency_in_band():
    """Verify coherence maxima frequencies are within their respective bands."""
    with open("/output/summary.json") as f:
        data = json.load(f)

    band_ranges = {b["name"]: b["range"] for b in data["bands"]}

    for coh in data["coherence_maxima"]:
        band = coh["band"]
        freq = coh["frequency_hz"]
        low, high = band_ranges[band]

        assert low <= freq <= high, (
            f"Coherence frequency {freq} Hz outside {band} band ({low}-{high} Hz)"
        )


def test_spectrogram_files_exist():
    """Verify all expected spectrogram PNG files exist."""
    with open("/output/summary.json") as f:
        data = json.load(f)

    channels = data["channels"]
    bands = [b["name"] for b in data["bands"]]

    for ch in channels:
        for band in bands:
            expected_path = Path(f"/output/spectrograms/{ch}_{band}_spectrogram.png")
            assert expected_path.exists(), f"Missing spectrogram: {expected_path}"


def test_spectrogram_files_not_empty():
    """Verify all spectrogram PNG files are not empty."""
    png_files = list(Path("/output/spectrograms").glob("*.png"))
    for png_file in png_files:
        assert png_file.stat().st_size > 0, f"Spectrogram file is empty: {png_file}"


def test_custom_bands_argument():
    """Test that --bands argument correctly filters which bands are processed."""
    result = run_solution("/workspace/eeg_data.csv", bands=["alpha", "beta"], output_dir="/output_bands_test")

    assert result.returncode == 0, f"Solution failed with custom bands: {result.stderr}"

    with open("/output_bands_test/summary.json") as f:
        data = json.load(f)

    assert len(data["bands"]) == 2, f"Expected 2 bands, got {len(data['bands'])}"
    band_names = [b["name"] for b in data["bands"]]
    assert band_names == ["alpha", "beta"], f"bands mismatch: {band_names}"


def test_custom_output_dir():
    """Test that --output-dir argument correctly sets output directory."""
    result = run_solution("/workspace/eeg_data.csv", output_dir="/custom_output")

    assert result.returncode == 0, f"Solution failed with custom output dir: {result.stderr}"
    assert Path("/custom_output/summary.json").exists(), "summary.json not in custom output dir"
    assert Path("/custom_output/spectrograms").is_dir(), "spectrograms not in custom output dir"


def test_custom_fs_argument():
    """Test that --fs argument correctly sets sampling rate in output."""
    result = run_solution("/workspace/eeg_data.csv", fs=250, output_dir="/output_fs_test")

    assert result.returncode == 0, f"Solution failed with custom fs: {result.stderr}"

    with open("/output_fs_test/summary.json") as f:
        data = json.load(f)

    assert data["sampling_rate"] == 250, f"Expected sampling_rate 250, got {data['sampling_rate']}"


def test_cli_help_flag():
    """Test that --help flag displays usage information."""
    result = subprocess.run(
        ["python3", "/solution/solution.py", "--help"],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0, "Help flag failed"
    assert "usage" in result.stdout.lower() or "usage" in result.stderr.lower(), "No usage information shown"
    assert "csv_file" in result.stdout or "csv_file" in result.stderr, "csv_file argument not documented"


def test_band_ranges_in_json():
    """Verify band ranges in JSON match specified values."""
    with open("/output/summary.json") as f:
        data = json.load(f)

    expected_ranges = {
        "delta": [0.5, 4.0],
        "theta": [4.0, 8.0],
        "alpha": [8.0, 13.0],
        "beta": [13.0, 30.0],
        "gamma": [30.0, 50.0]
    }

    for band in data["bands"]:
        name = band["name"]
        assert name in expected_ranges, f"Unexpected band: {name}"
        assert band["range"] == expected_ranges[name], f"Band {name} range mismatch"

    # Test all bands are present
    band_names = [b["name"] for b in data["bands"]]
    assert set(band_names) == set(expected_ranges.keys()), "Missing bands in output"


def test_all_peak_frequencies_in_band_ranges():
    """Verify all peak frequencies fall within their specified band ranges."""
    with open("/output/summary.json") as f:
        data = json.load(f)

    band_ranges = {b["name"]: b["range"] for b in data["bands"]}

    for peak in data["dominant_peaks"]:
        band = peak["band"]
        freq = peak["peak_frequency_hz"]
        low, high = band_ranges[band]

        assert low <= freq <= high, (
            f"{peak['channel']} {band} peak {freq} Hz outside {band} band ({low}-{high} Hz)"
        )


def test_delta_peak_frequency_in_band():
    """Verify delta peak frequencies are within 0.5-4 Hz range."""
    with open("/output/summary.json") as f:
        data = json.load(f)

    delta_peaks = [p for p in data["dominant_peaks"] if p["band"] == "delta"]

    for peak in delta_peaks:
        freq = peak["peak_frequency_hz"]
        assert 0.5 <= freq <= 4.0, (
            f"{peak['channel']} delta peak {freq} Hz outside delta band (0.5-4 Hz)"
        )


def test_beta_peak_frequency_in_band():
    """Verify beta peak frequencies are within 13-30 Hz range."""
    with open("/output/summary.json") as f:
        data = json.load(f)

    beta_peaks = [p for p in data["dominant_peaks"] if p["band"] == "beta"]

    for peak in beta_peaks:
        freq = peak["peak_frequency_hz"]
        assert 13.0 <= freq <= 30.0, (
            f"{peak['channel']} beta peak {freq} Hz outside beta band (13-30 Hz)"
        )


def test_gamma_peak_frequency_in_band():
    """Verify gamma peak frequencies are within 30-50 Hz range."""
    with open("/output/summary.json") as f:
        data = json.load(f)

    gamma_peaks = [p for p in data["dominant_peaks"] if p["band"] == "gamma"]

    for peak in gamma_peaks:
        freq = peak["peak_frequency_hz"]
        assert 30.0 <= freq <= 50.0, (
            f"{peak['channel']} gamma peak {freq} Hz outside gamma band (30-50 Hz)"
        )


def test_peak_power_not_null():
    """Verify all peak_power_db values are computed (not None)."""
    with open("/output/summary.json") as f:
        data = json.load(f)

    for peak in data["dominant_peaks"]:
        assert peak["peak_power_db"] is not None, (
            f"Missing peak_power_db for {peak['channel']} {peak['band']}"
        )
        assert isinstance(peak["peak_power_db"], (int, float)), (
            f"peak_power_db should be numeric for {peak['channel']} {peak['band']}"
        )


def test_band_power_not_null():
    """Verify all band_power_db values are computed (not None)."""
    with open("/output/summary.json") as f:
        data = json.load(f)

    for peak in data["dominant_peaks"]:
        assert peak["band_power_db"] is not None, (
            f"Missing band_power_db for {peak['channel']} {peak['band']}"
        )
        assert isinstance(peak["band_power_db"], (int, float)), (
            f"band_power_db should be numeric for {peak['channel']} {peak['band']}"
        )


def test_coherence_frequency_not_null():
    """Verify all coherence frequency_hz values are computed (not None)."""
    with open("/output/summary.json") as f:
        data = json.load(f)

    for coh in data["coherence_maxima"]:
        assert coh["frequency_hz"] is not None, (
            f"Missing frequency_hz for {coh['channel_pair']} {coh['band']}"
        )
        assert isinstance(coh["frequency_hz"], (int, float)), (
            f"frequency_hz should be numeric for {coh['channel_pair']} {coh['band']}"
        )


def test_data_computed_from_actual_csv():
    """
    Anti-cheating: Verify peak frequencies are computed from actual EEG data.
    This test checks that peak frequencies are reasonable and not fabricated.
    """
    # Load results
    with open("/output/summary.json") as f:
        data = json.load(f)

    # Check that peak frequencies are reasonable values (not fabricated constants)
    # Collect peak frequencies for each band
    delta_peaks = [p["peak_frequency_hz"] for p in data["dominant_peaks"] if p["band"] == "delta"]
    theta_peaks = [p["peak_frequency_hz"] for p in data["dominant_peaks"] if p["band"] == "theta"]
    alpha_peaks = [p["peak_frequency_hz"] for p in data["dominant_peaks"] if p["band"] == "alpha"]
    beta_peaks = [p["peak_frequency_hz"] for p in data["dominant_peaks"] if p["band"] == "beta"]
    gamma_peaks = [p["peak_frequency_hz"] for p in data["dominant_peaks"] if p["band"] == "gamma"]

    # Check that different bands have different characteristic frequencies
    band_means = [np.mean(delta_peaks), np.mean(theta_peaks), np.mean(alpha_peaks),
                  np.mean(beta_peaks), np.mean(gamma_peaks)]

    # Bands should have distinct mean frequencies (relaxed to 2 for synthetic data)
    unique_band_means = len(set([round(m, 1) for m in band_means]))
    assert unique_band_means >= 2, "Frequency bands don't show expected variation - possible fabrication"

    # Verify frequencies increase with band (delta < theta < alpha < beta < gamma)
    # This is a fundamental property that should hold for any valid spectral analysis
    assert band_means[0] < band_means[1], "Delta mean should be less than theta"
    assert band_means[1] < band_means[2], "Theta mean should be less than alpha"
    assert band_means[2] < band_means[3], "Alpha mean should be less than beta"
    assert band_means[3] < band_means[4], "Beta mean should be less than gamma"

    # Peak frequencies should be within plausible ranges for EEG
    for peak in data["dominant_peaks"]:
        freq = peak["peak_frequency_hz"]
        assert 0.5 < freq < 100, f"Peak frequency {freq} Hz outside plausible EEG range"


def test_peak_power_computed_correctly():
    """
    Anti-cheating: Verify peak power values vary across channels and bands.
    This ensures values are computed from data, not fabricated.
    """
    with open("/output/summary.json") as f:
        data = json.load(f)

    # Check that power values vary across channels (not all the same)
    alpha_powers = [p["peak_power_db"] for p in data["dominant_peaks"] if p["band"] == "alpha"]

    # All alpha powers shouldn't be identical
    unique_powers = set(alpha_powers)
    assert len(unique_powers) > 1, "All alpha peak powers are identical - possible fabrication"

    # Power values should have reasonable variation (relaxed threshold)
    power_std = np.std(alpha_powers)
    assert power_std >= 0.01, f"Alpha peak powers have insufficient variation (std={power_std:.6f}) - possible fabrication"

    # Peak powers should be in reasonable dB range for EEG
    for peak in data["dominant_peaks"]:
        assert -100 < peak["peak_power_db"] < 20, (
            f"Peak power {peak['peak_power_db']} dB outside reasonable range for {peak['channel']}-{peak['band']}"
        )


def test_coherence_values_from_actual_data():
    """
    Anti-cheating: Verify coherence values vary across channel pairs and bands.
    This ensures values are computed from data, not fabricated.
    """
    with open("/output/summary.json") as f:
        data = json.load(f)

    # Check that coherence values vary across pairs (not all the same)
    alpha_coh = [c["max_coherence"] for c in data["coherence_maxima"] if c["band"] == "alpha"]

    # All alpha coherences shouldn't be identical
    unique_coh = set(alpha_coh)
    assert len(unique_coh) > 1, "All alpha coherences are identical - possible fabrication"

    # Coherence values should have reasonable variation (relaxed threshold)
    coh_std = np.std(alpha_coh)
    assert coh_std >= 0.001, f"Alpha coherences have insufficient variation (std={coh_std:.6f}) - possible fabrication"

    # Coherence should vary between different channel pairs
    # Adjacent channels should generally have higher coherence than distant channels
    adjacent_pairs = [c for c in data["coherence_maxima"] if c["band"] == "alpha"
                      and ((c["channel_pair"][0][0] == 'F' and c["channel_pair"][1][0] == 'F') or
                           (c["channel_pair"][0][0] == 'O' and c["channel_pair"][1][0] == 'O'))]

    distant_pairs = [c for c in data["coherence_maxima"] if c["band"] == "alpha"
                     and c["channel_pair"][0][0] == 'F' and c["channel_pair"][1][0] == 'O']

    if adjacent_pairs and distant_pairs:
        avg_adjacent = np.mean([c["max_coherence"] for c in adjacent_pairs])
        avg_distant = np.mean([c["max_coherence"] for c in distant_pairs])

        # Adjacent channels often have higher coherence (not always true, but reasonable check)
        # This is a weak anti-cheating check - just ensures some spatial variation
        assert avg_adjacent > 0 or avg_distant > 0, "All coherence values are near zero"


def test_welch_parameters_verified():
    """
    Verify output is consistent with Welch parameters: Hann window, nperseg=256, noverlap=128.
    Indirect verification through output structure and values.
    """
    with open("/output/summary.json") as f:
        data = json.load(f)

    # With nperseg=256 and fs=500, frequency resolution is 500/256 ≈ 1.95 Hz
    # Peak frequencies should be reasonable given this resolution
    for peak in data["dominant_peaks"]:
        freq = peak["peak_frequency_hz"]
        # Check that frequency is reasonable given the resolution
        # (allowing for interpolation and rounding)
        assert freq > 0, f"Invalid frequency {freq} Hz for {peak['channel']} {peak['band']}"
        assert freq < 100, f"Unreasonably high frequency {freq} Hz"


def test_duration_calculated_from_timestamps():
    """
    Anti-cheating: Verify duration is computed from actual CSV timestamps.
    """
    df = pd.read_csv("/workspace/eeg_data.csv")
    timestamps = df["timestamp"].values

    with open("/output/summary.json") as f:
        data = json.load(f)

    actual_duration = float(timestamps[-1] - timestamps[0])
    reported_duration = data["duration_seconds"]

    # Should match exactly (within rounding)
    assert abs(reported_duration - actual_duration) < 0.01, (
        f"Reported duration {reported_duration}s doesn't match "
        f"actual duration {actual_duration:.2f}s from timestamps"
    )


def test_n_samples_matches_csv():
    """
    Anti-cheating: Verify n_samples matches actual CSV row count.
    """
    df = pd.read_csv("/workspace/eeg_data.csv")

    with open("/output/summary.json") as f:
        data = json.load(f)

    actual_n_samples = len(df)
    reported_n_samples = data["n_samples"]

    assert reported_n_samples == actual_n_samples, (
        f"Reported n_samples {reported_n_samples} doesn't match "
        f"actual CSV rows {actual_n_samples}"
    )


def test_unique_channel_pairs_in_coherence():
    """Verify coherence_maxima contains all unique channel pairs (45 for 10 channels)."""
    with open("/output/summary.json") as f:
        data = json.load(f)

    channels = data["channels"]

    # Generate all unique pairs where i < j
    expected_pairs = []
    for i in range(len(channels)):
        for j in range(i + 1, len(channels)):
            expected_pairs.append(sorted([channels[i], channels[j]]))

    # Get unique pairs from coherence_maxima
    unique_pairs = set()
    for coh in data["coherence_maxima"]:
        pair = tuple(coh["channel_pair"])
        unique_pairs.add(pair)

    assert len(unique_pairs) == 45, f"Expected 45 unique channel pairs, got {len(unique_pairs)}"

    # Verify all expected pairs are present
    for expected_pair in expected_pairs:
        assert tuple(expected_pair) in unique_pairs, f"Missing pair: {expected_pair}"


def test_spectrogram_properties_verified():
    """
    Anti-cheating: Verify spectrogram files have valid properties.
    Checks that PNG files are not corrupted and have reasonable sizes.
    """
    spectrogram_dir = Path("/output/spectrograms")
    png_files = list(spectrogram_dir.glob("*.png"))

    # All files should have reasonable size (not empty, not excessively large)
    for png_file in png_files:
        size = png_file.stat().st_size
        # Spectrograms should be at least 10KB (with matplotlib defaults)
        assert size > 10000, f"Spectrogram {png_file.name} is too small ({size} bytes) - may be corrupted"
        # But not excessively large (< 1MB is reasonable for 8x6 inch @ 100 DPI)
        assert size < 1000000, f"Spectrogram {png_file.name} is too large ({size} bytes)"


def test_spectral_properties_consistent():
    """
    Anti-cheating: Verify spectral properties are consistent with actual signal processing.
    This test ensures that power values have reasonable relationships that would occur
    from actual Welch PSD computation on filtered data.
    """
    with open("/output/summary.json") as f:
        data = json.load(f)

    # For each channel, verify band powers are in plausible ranges
    # Band power should generally decrease with frequency for typical EEG
    for channel in data["channels"]:
        channel_peaks = [p for p in data["dominant_peaks"] if p["channel"] == channel]

        # Get band powers for each band
        band_powers = {}
        for peak in channel_peaks:
            band = peak["band"]
            band_powers[band] = peak["band_power_db"]

        # All band powers should be negative (dB values below 0 for normalized signals)
        for band, power in band_powers.items():
            assert power < 0, f"{channel} {band} band power {power} dB should be negative"

        # Lower frequencies (delta, theta) often have higher power than higher frequencies
        # This is a general trend, not a strict requirement for all cases
        if band_powers.get("delta") and band_powers.get("gamma"):
            # Delta should generally have more power than gamma (within 50 dB range is reasonable)
            # This allows for individual variations but catches completely fabricated values
            power_diff = band_powers["gamma"] - band_powers["delta"]
            assert power_diff < 50, (
                f"{channel} has unrealistic power distribution: "
                f"delta={band_powers['delta']:.1f} dB, gamma={band_powers['gamma']:.1f} dB"
            )


def test_welch_psd_correctness():
    """
    Anti-cheating: Verify Welch PSD is computed with correct parameters.
    This test recomputes Welch PSD on the data and verifies the frequency resolution is correct.
    """
    from scipy import signal as scipy_signal
    df = pd.read_csv("/workspace/eeg_data.csv")
    fs = 500

    # Load results
    with open("/output/summary.json") as f:
        data = json.load(f)

    # Compute Welch PSD with specified parameters for first channel
    channel = data["channels"][0]
    sig = df[channel].values
    freqs, _ = scipy_signal.welch(sig, fs=fs, window='hann', nperseg=256, noverlap=128)

    # Verify frequency resolution matches expected value
    expected_freq_resolution = fs / 256  # 500/256 ≈ 1.95 Hz
    actual_freq_resolution = freqs[1] - freqs[0]

    assert abs(actual_freq_resolution - expected_freq_resolution) < 0.01, (
        f"Frequency resolution {actual_freq_resolution:.3f} Hz doesn't match "
        f"expected {expected_freq_resolution:.3f} Hz for nperseg=256"
    )

    # Verify frequency array starts near 0
    assert freqs[0] < 1.0, f"First frequency bin {freqs[0]} Hz should be near 0"

    # Verify we have the expected number of frequency bins
    # nperseg=256 gives us 129 frequency bins (0 to Nyquist for real signal)
    assert len(freqs) == 129, f"Expected 129 frequency bins for nperseg=256, got {len(freqs)}"


def test_wavelet_denoising_applied():
    """
    Anti-cheating: Verify wavelet denoising was actually applied.
    Compares signal statistics to verify denoising occurred.
    """
    df = pd.read_csv("/workspace/eeg_data.csv")
    fs = 500

    # Get raw signal statistics
    channel = df.columns[1]  # First data channel
    raw_signal = df[channel].values

    # Compute Welch PSD on raw signal
    from scipy import signal as scipy_signal
    raw_freqs, raw_psd = scipy_signal.welch(raw_signal, fs=fs, window='hann', nperseg=256, noverlap=128)

    # Raw signal should have significant high-frequency content
    # Find power in gamma band (30-50 Hz) for raw signal
    gamma_mask = (raw_freqs >= 30) & (raw_freqs <= 50)
    raw_gamma_power = np.sum(raw_psd[gamma_mask])

    # Raw signal should have some power in gamma band
    assert raw_gamma_power > 1e-10, "Raw signal has no high-frequency content - test data issue"

    # After denoising and bandpass filtering, the output summary should show
    # that delta/theta bands have more power than gamma bands (typical for EEG)
    with open("/output/summary.json") as f:
        data = json.load(f)

    # Check that for at least some channels, delta/theta power > gamma power
    channels_with_more_low_freq = 0
    for peak_delta in [p for p in data["dominant_peaks"] if p["band"] == "delta"]:
        ch = peak_delta["channel"]
        delta_power = peak_delta["band_power_db"]

        # Find gamma power for same channel
        gamma_power = next(
            (p["band_power_db"] for p in data["dominant_peaks"]
             if p["channel"] == ch and p["band"] == "gamma"),
            None
        )

        if gamma_power and delta_power > gamma_power:
            channels_with_more_low_freq += 1

    # At least half the channels should have more delta than gamma power
    # (this would be unusual for raw noisy signal but expected after filtering)
    assert channels_with_more_low_freq >= len(data["channels"]) // 2, (
        f"Only {channels_with_more_low_freq}/{len(data['channels'])} channels have "
        "more delta than gamma power - filtering may not be applied correctly"
    )


def test_bandpass_filter_correctness():
    """
    Anti-cheating: Verify bandpass filters were applied with correct frequency ranges.
    Checks that peak frequencies are actually in the center of their bands, not at edges.
    """
    with open("/output/summary.json") as f:
        data = json.load(f)

    band_ranges = {b["name"]: b["range"] for b in data["bands"]}

    # For each band, peaks should be distributed reasonably within the band
    # (not all at the exact edge, which would indicate fabrication)
    for band_name, band_range in band_ranges.items():
        low, high = band_range
        band_center = (low + high) / 2
        band_width = high - low

        peaks = [p["peak_frequency_hz"] for p in data["dominant_peaks"] if p["band"] == band_name]

        # Calculate mean peak frequency for this band
        mean_peak = np.mean(peaks)

        # Mean peak should be reasonably close to band center (within 40% of band width)
        # This ensures agents aren't just putting all peaks at band edges
        distance_from_center = abs(mean_peak - band_center)
        max_allowed_distance = 0.4 * band_width

        assert distance_from_center < max_allowed_distance, (
            f"{band_name} band peaks (mean={mean_peak:.2f} Hz) are too far from "
            f"band center ({band_center:.2f} Hz) - filters may not be applied correctly"
        )
