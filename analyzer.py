"""
Full-Spectrum Liquid Wave Breathing & Clap Punch Visualizer
===========================================================
Captures the full dynamic range of music across all frequencies:
1. Multi-Band Reactive Energy:
   - Bass & Sub-Bass (35 - 280 Hz): Provides deep rhythmic breathing bounce.
   - Mid-Band (300 - 4500 Hz): Follows vocals, chords, and melodic flow.
   - High-Band (4.5 - 16 kHz): Adds crisp treble rhythm texture.
2. Liquid Sinusoidal Wave Follower (15 - 75):
   - 2nd-order smooth follower ensures the LED swells and breathes organically
     like smooth ocean waves with Automatic Gain Control (AGC).
3. High-Beam Clap Punch (255):
   - Instant 100% explosion on handclaps, snares, and drum hits, settling
     seamlessly back into the wave.
"""

import time
from collections import deque
import numpy as np


class RhythmAnalyzer:
    """
    Extracts full-spectrum liquid wave breathing and high-beam clap punches.
    """

    def __init__(self, sample_rate=44100, block_size=512, history_len=40):
        self.sample_rate = sample_rate
        self.block_size = block_size
        self.history_len = history_len

        self.bin_freq = sample_rate / block_size  # ~86.13 Hz per bin

        # Frequency Band Bins (512-sample FFT):
        # 1. Bass: 35 Hz - 280 Hz (bins 1 to 4)
        self.bass_min_bin = 1
        self.bass_max_bin = max(3, int(280.0 / self.bin_freq) + 1)

        # 2. Mid / Clap: 300 Hz - 4500 Hz (bins 4 to 53)
        self.mid_min_bin = max(1, int(300.0 / self.bin_freq))
        self.mid_max_bin = int(4500.0 / self.bin_freq) + 1

        # 3. Highs / Treble: 4500 Hz - 16000 Hz (bins 53 to 186)
        self.hihat_min_bin = int(4500.0 / self.bin_freq)
        self.hihat_max_bin = min(int(16000.0 / self.bin_freq) + 1, block_size // 2)

        # State tracking
        self.prev_log_spectrum = None

        # Automatic Gain Control (AGC) tracking buffers (~2 seconds)
        self.peak_history = deque(maxlen=history_len * 2)
        self.noise_floor_history = deque(maxlen=history_len * 2)
        self.clap_flux_history = deque(maxlen=history_len)

        # Liquid wave follower states
        self.wave_state = 0.0
        self.envelope = 0.0
        self.last_clap_time = 0.0
        self.clap_debounce_sec = 0.080

        self.hann_window = np.hanning(block_size)

    def process_frame(self, indata, current_time=None):
        """
        Processes audio block and produces liquid wave brightness (15 to 255).
        """
        if current_time is None:
            current_time = time.time()

        samples = indata.flatten()
        n_samples = len(samples)
        if n_samples == 0:
            return {
                'brightness': 0, 'is_clap': False, 'wave_level': 0,
                'rms': 0.0, 'clap_flux': 0.0, 'bass_energy': 0.0
            }

        # 1. RMS Amplitude & Crest Factor
        rms = float(np.sqrt(np.mean(samples**2)))
        peak = float(np.max(np.abs(samples)))
        crest_factor = (peak / (rms + 1e-5)) if rms > 1e-5 else 0.0

        # True digital silence gate
        if rms < 0.001:
            self.wave_state = max(0.0, self.wave_state * 0.80)
            self.envelope = max(0.0, self.envelope * 0.80)
            self.prev_log_spectrum = None
            return {
                'brightness': int(self.envelope),
                'is_clap': False,
                'wave_level': int(self.wave_state),
                'rms': rms,
                'clap_flux': 0.0,
                'bass_energy': 0.0
            }

        # 2. Windowed FFT & Log-Magnitude Spectrum
        if n_samples == self.block_size:
            windowed = samples * self.hann_window
        else:
            windowed = samples * np.hanning(n_samples)

        fft_complex = np.fft.rfft(windowed)
        magnitude = np.abs(fft_complex) / (n_samples / 2)
        log_spectrum = np.log1p(25.0 * magnitude)

        # 3. Full-Spectrum Multi-Band Extraction
        # Bass Energy (35 - 280 Hz)
        bass_mag = magnitude[self.bass_min_bin : self.bass_max_bin]
        bass_energy = float(np.sum(bass_mag**2)) * 12.0

        # Mid-band Energy (300 - 4500 Hz)
        mid_mag = magnitude[self.mid_min_bin : self.mid_max_bin]
        mid_energy = float(np.sum(mid_mag**2)) * 6.0

        # Spectral Flux across Mids and Highs
        if self.prev_log_spectrum is not None and len(self.prev_log_spectrum) == len(log_spectrum):
            pos_diff = np.maximum(0.0, log_spectrum - self.prev_log_spectrum)
            clap_flux = float(np.sum(pos_diff[self.mid_min_bin : self.mid_max_bin]))
            hihat_flux = float(np.sum(pos_diff[self.hihat_min_bin : self.hihat_max_bin]))
        else:
            clap_flux = float(np.sum(log_spectrum[self.mid_min_bin : self.mid_max_bin])) * 0.5
            hihat_flux = float(np.sum(log_spectrum[self.hihat_min_bin : self.hihat_max_bin])) * 0.5

        self.prev_log_spectrum = log_spectrum

        # ----------------------------------------------------------------------
        # 4. FULL-SPECTRUM LIQUID WAVE BREATHING (15 - 75)
        # ----------------------------------------------------------------------
        # Blends volume, bass bounce, melody mids, and treble texture
        reactive_energy = (rms * 1.3) + (bass_energy * 0.6) + (mid_energy * 0.4) + (hihat_flux * 0.3)

        self.noise_floor_history.append(rms)
        self.peak_history.append(reactive_energy)

        noise_floor = float(np.percentile(self.noise_floor_history, 15)) if len(self.noise_floor_history) > 6 else 0.003
        dynamic_peak = float(np.percentile(self.peak_history, 90)) if len(self.peak_history) > 6 else 0.05
        dynamic_peak = max(dynamic_peak, noise_floor + 0.010)

        # Smooth normalized dynamic curve
        excess = max(0.0, reactive_energy - noise_floor)
        norm = float(np.clip(excess / (dynamic_peak - noise_floor + 1e-4), 0.0, 1.0))

        # Raised-cosine wave curve mapped smoothly between 14 and 72 brightness
        target_wave = 14.0 + 58.0 * (np.sin(np.pi * 0.5 * norm) ** 1.3)

        # Asymmetrical liquid smoother (smooth natural swell, gentle wave decay)
        if target_wave > self.wave_state:
            self.wave_state += (target_wave - self.wave_state) * 0.22  # Smooth swell
        else:
            self.wave_state += (target_wave - self.wave_state) * 0.08  # Liquid decay

        # ----------------------------------------------------------------------
        # 5. HIGH-BEAM CLAP / TRANSIENT PUNCH (255)
        # ----------------------------------------------------------------------
        clap_med = float(np.median(self.clap_flux_history)) if len(self.clap_flux_history) >= 2 else 0.005
        self.clap_flux_history.append(clap_flux)

        time_since_clap = current_time - self.last_clap_time
        is_clap = (
            (clap_flux > clap_med * 2.0 + 0.020) and
            (clap_flux >= 0.015) and
            (crest_factor >= 2.2 or clap_flux > 0.04) and
            (time_since_clap >= self.clap_debounce_sec) and
            (peak >= 0.030)
        )

        if is_clap:
            self.last_clap_time = current_time
            self.envelope = 255.0
            final_brightness = 255
        else:
            # Smoothly settle back into the liquid wave
            if self.envelope > self.wave_state:
                self.envelope = max(self.wave_state, self.envelope * 0.86)
            else:
                self.envelope = self.wave_state

            final_brightness = int(np.clip(self.envelope, 0, 255))

        return {
            'brightness': final_brightness,
            'is_clap': is_clap,
            'wave_level': int(self.wave_state),
            'rms': rms,
            'clap_flux': clap_flux,
            'bass_energy': bass_energy
        }
