"""
Liquid Wave Breathing Analyzer with Zero Silence Activity & Clap Punch
=======================================================================
1. Strict Silence Gate: Completely OFF (0) when no music is playing.
2. 2nd-Order Liquid Wave Smoother: Generates silky, fluid breathing waves
   following the music's volume and bassline without any jitter or glitching.
3. High-Beam Clap Punch: Instant 100% explosion (255) on handclaps and snares,
   settling seamlessly back into the wave.
"""

import time
from collections import deque
import numpy as np


class RhythmAnalyzer:
    """
    Produces liquid wave breathing with zero silence noise and 255 clap punches.
    """

    def __init__(self, sample_rate=44100, block_size=512, history_len=35):
        self.sample_rate = sample_rate
        self.block_size = block_size
        self.history_len = history_len

        self.bin_freq = sample_rate / block_size  # ~86.13 Hz per bin

        # Frequency Band Bins (512-sample FFT):
        # 1. Bass: 35 Hz - 260 Hz (bins 1 to 4)
        self.bass_min_bin = 1
        self.bass_max_bin = max(3, int(260.0 / self.bin_freq) + 1)

        # 2. Clap / Snare Mid: 800 Hz - 4500 Hz (bins 9 to 53)
        self.clap_min_bin = int(800.0 / self.bin_freq)
        self.clap_max_bin = int(4500.0 / self.bin_freq) + 1

        # State tracking
        self.prev_log_spectrum = None

        # Automatic Gain Control (AGC) buffers (~1.5 seconds)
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
        Processes audio block and outputs liquid wave brightness (0 to 255).
        """
        if current_time is None:
            current_time = time.time()

        samples = indata.flatten()
        n_samples = len(samples)
        if n_samples == 0:
            return {
                'brightness': 0, 'is_clap': False, 'is_silent': True,
                'wave_level': 0, 'rms': 0.0, 'clap_flux': 0.0
            }

        # 1. RMS Amplitude & Crest Factor
        rms = float(np.sqrt(np.mean(samples**2)))
        peak = float(np.max(np.abs(samples)))
        crest_factor = (peak / (rms + 1e-5)) if rms > 1e-5 else 0.0

        # Dynamic Noise Floor & Peak Tracking
        self.noise_floor_history.append(rms)
        noise_floor = float(np.percentile(self.noise_floor_history, 20)) if len(self.noise_floor_history) > 5 else 0.002

        # ----------------------------------------------------------------------
        # 2. STRICT SILENCE GATE (Zero Activity in Silence)
        # ----------------------------------------------------------------------
        is_silent = (rms < 0.0035) or (rms <= noise_floor * 1.30)
        if is_silent:
            # Smoothly fade wave to absolute 0
            self.wave_state = max(0.0, self.wave_state * 0.70)
            self.envelope = max(0.0, self.envelope * 0.70)
            self.prev_log_spectrum = None
            return {
                'brightness': int(self.envelope) if self.envelope > 1.0 else 0,
                'is_clap': False,
                'is_silent': True,
                'wave_level': 0,
                'rms': rms,
                'clap_flux': 0.0
            }

        # 3. Windowed FFT Spectrum
        if n_samples == self.block_size:
            windowed = samples * self.hann_window
        else:
            windowed = samples * np.hanning(n_samples)

        fft_complex = np.fft.rfft(windowed)
        magnitude = np.abs(fft_complex) / (n_samples / 2)
        log_spectrum = np.log1p(25.0 * magnitude)

        # 4. Multi-Band Feature Extraction
        bass_mag = magnitude[self.bass_min_bin : self.bass_max_bin]
        bass_energy = float(np.sum(bass_mag**2)) * 10.0

        if self.prev_log_spectrum is not None and len(self.prev_log_spectrum) == len(log_spectrum):
            pos_diff = np.maximum(0.0, log_spectrum - self.prev_log_spectrum)
            clap_flux = float(np.sum(pos_diff[self.clap_min_bin : self.clap_max_bin]))
        else:
            clap_flux = float(np.sum(log_spectrum[self.clap_min_bin : self.clap_max_bin])) * 0.5

        self.prev_log_spectrum = log_spectrum

        # ----------------------------------------------------------------------
        # 5. LIQUID WAVE BREATHING FOLLOWER (Sinusoidal Curve)
        # ----------------------------------------------------------------------
        music_energy = (rms * 1.5) + (bass_energy * 0.4)
        self.peak_history.append(music_energy)

        dynamic_peak = float(np.percentile(self.peak_history, 90)) if len(self.peak_history) > 5 else 0.06
        dynamic_peak = max(dynamic_peak, 0.015)

        norm = float(np.clip((music_energy - noise_floor) / (dynamic_peak + 1e-4), 0.0, 1.0))
        # Raised-cosine wave curve (12 to 70 brightness)
        target_wave = 12.0 + 58.0 * (np.sin(np.pi * 0.5 * norm) ** 1.5)

        # Asymmetrical liquid smoother (smooth swell, gentle release)
        if target_wave > self.wave_state:
            self.wave_state += (target_wave - self.wave_state) * 0.22  # Smooth swell
        else:
            self.wave_state += (target_wave - self.wave_state) * 0.09  # Gentle wave release

        # ----------------------------------------------------------------------
        # 6. HIGH-BEAM CLAP PUNCH (255)
        # ----------------------------------------------------------------------
        clap_med = float(np.median(self.clap_flux_history)) if len(self.clap_flux_history) >= 2 else 0.005
        self.clap_flux_history.append(clap_flux)

        time_since_clap = current_time - self.last_clap_time

        is_clap = (
            (clap_flux > clap_med * 2.0 + 0.025) and
            (clap_flux >= 0.020) and
            (crest_factor >= 2.3 or clap_flux > 0.05) and
            (time_since_clap >= self.clap_debounce_sec)
        )

        if is_clap:
            self.last_clap_time = current_time
            # Strike hard to 100% High Beam
            self.envelope = 255.0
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
            'is_silent': False,
            'wave_level': int(self.wave_state),
            'rms': rms,
            'clap_flux': clap_flux
        }
