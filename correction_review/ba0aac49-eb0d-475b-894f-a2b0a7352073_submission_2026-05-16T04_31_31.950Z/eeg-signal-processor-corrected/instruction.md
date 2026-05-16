# EEG Signal Processor - Spectral Analysis & Coherence

## Overview

Build a Python CLI tool for processing multichannel electroencephalography (EEG) time-series data. Your tool will apply wavelet denoising, filter frequency bands, compute power spectral densities, and measure inter-channel coherence.

## Requirements

Your tool must:

1. Load multichannel EEG data from a CSV file
2. Apply discrete wavelet denoising to each channel (Daubechies 4, level 5, soft thresholding)
3. Design 4th-order Butterworth bandpass filters for user-specified frequency bands
4. Filter each channel for each frequency band
5. Compute Welch power spectral density for each channel-band combination
6. Find dominant spectral peaks in each band
7. Compute pairwise magnitude-squared coherence between all channel pairs
8. Find coherence maxima in each frequency band
9. Generate spectrogram plots for each channel-band combination
10. Output JSON summary with spectral peaks and coherence maxima

## Input Format

### CSV File

```
timestamp,Fp1,Fp2,F3,F4,C3,C4,P3,P4,O1,O2
0.000,12.4,13.7,12.3,12.4,14.7,12.5,11.1,13.0,15.3,13.3
0.002,12.5,14.1,13.8,11.4,15.5,11.8,12.6,12.9,14.0,13.5
...
```

- Sampling rate: 500 Hz
- First column: timestamp (seconds)
- Remaining columns: EEG channel data (μV)
- CSV location: `/workspace/eeg_data.csv`

### Frequency Bands

| Band | Range (Hz) |
|------|------------|
| delta | 0.5 - 4 |
| theta | 4 - 8 |
| alpha | 8 - 13 |
| beta | 13 - 30 |
| gamma | 30 - 50 |

## CLI Interface

```bash
python3 /solution/solution.py <csv_file> --bands <bands> --output-dir <dir> --fs <rate>
```

**Arguments:**
- `csv_file`: Path to EEG CSV file (required)
- `--bands`: Space-separated band names (default: all 5 bands)
- `--output-dir`: Output directory (default: `/output`)
- `--fs`: Sampling rate Hz (default: 500)
- `--help`: Display usage information

Example:
```bash
python3 /solution/solution.py /workspace/eeg_data.csv --bands alpha beta
```

## Output Files

### `/output/summary.json`

```json
{
  "sampling_rate": 500,
  "duration_seconds": 10.0,
  "n_channels": 10,
  "n_samples": 5000,
  "channels": ["Fp1", "Fp2", "F3", "F4", "C3", "C4", "P3", "P4", "O1", "O2"],
  "bands": [
    {"name": "delta", "range": [0.5, 4.0]},
    {"name": "theta", "range": [4.0, 8.0]},
    {"name": "alpha", "range": [8.0, 13.0]},
    {"name": "beta", "range": [13.0, 30.0]},
    {"name": "gamma", "range": [30.0, 50.0]}
  ],
  "dominant_peaks": [
    {
      "channel": "Fp1",
      "band": "alpha",
      "peak_frequency_hz": 10.2,
      "peak_power_db": -5.3,
      "band_power_db": -2.1
    }
  ],
  "coherence_maxima": [
    {
      "channel_pair": ["Fp1", "Fp2"],
      "band": "alpha",
      "max_coherence": 0.85,
      "frequency_hz": 10.5
    }
  ]
}
```

**Requirements:**
- `dominant_peaks`: n_channels × n_bands entries
- `coherence_maxima`: n_pairs × n_bands entries (45 unique channel pairs for 10 channels)
- Channel pairs must be sorted alphabetically

### `/output/spectrograms/*.png`

**File pattern:** `{channel}_{band}_spectrogram.png`

Total: 50 PNGs (10 channels × 5 bands)

**Requirements:**
- X-axis: Frequency (0-50 Hz), labeled "Frequency (Hz)"
- Y-axis: Power spectral density in dB, labeled "Power Spectral Density (dB)"
- Highlight band region with green transparent overlay
- Mark dominant peak with red circle marker (markersize=8)
- Title: "{channel} {band} band Power Spectral Density"
- Grid enabled
- Figure: 8×6 inches, 100 DPI
- Backend: matplotlib 'Agg' (non-interactive)
- Close figure after saving

## Technical Specifications

### Wavelet Denoising
- Wavelet: 'db4', decomposition level: 5
- Universal threshold (VisuShrink): `median(|detail_coeffs|) / 0.6745 × √(2 × ln(N))`
- Soft thresholding mode
- Library: pywt

### Butterworth Filters
- 4th order Butterworth IIR filter
- Zero-phase filtering (apply forward and backward using filtfilt)
- Normalize cutoff frequencies to Nyquist frequency (fs/2)
- Library: scipy.signal

### Welch PSD
- Window: Hann
- nperseg: 256 samples
- noverlap: 128 samples
- Library: scipy.signal.welch

### Coherence
- Magnitude-squared coherence
- Same parameters as Welch PSD
- Compute for all unique channel pairs where i < j (45 pairs for 10 channels)
- Library: scipy.signal.coherence

### Power Calculations
- dB conversion: `10 * log10(power + ε)` where ε = 1e-12
- Peak power: Power at dominant frequency in dB
- Band power: Total power in frequency range in dB

### Data Validation

Tests will verify:
- Peak frequencies are within specified band ranges
- Coherence values are in valid range [0, 1]
- Coherence frequencies are within band ranges
- Duration and sample count match CSV timestamps/rows
- Peak frequencies vary across different frequency bands (at least 2 bands have distinct mean frequencies)
- Peak power values show variation across channels (std >= 0.01 dB within same band)
- Coherence values show variation across channel pairs (std >= 0.001 within same band)
- Spectrogram files contain valid visualizations with required elements

**Algorithmic Correctness Verification:**
- Welch PSD frequency resolution must match nperseg=256 (129 frequency bins, 1.95 Hz resolution)
- Filtered signals show expected spectral properties (delta power > gamma power for most channels)
- Peak frequencies are near band centers (within 40% of band width), not at band edges
- Band powers are negative (dB values for normalized signals)
- All band powers follow physically realistic relationships (< 50 dB difference between delta and gamma)

## Success Criteria

1. `/solution/solution.py` exists and runs without errors
2. `/output/summary.json` exists with correct structure
3. `/output/spectrograms/` contains 50 valid PNG files
4. CLI flags work correctly (--help, --bands, --output-dir, --fs)
5. Spectrograms meet all visualization requirements

## REMEMBER

Run your solution on `/workspace/eeg_data.csv` before testing.

Good luck!
