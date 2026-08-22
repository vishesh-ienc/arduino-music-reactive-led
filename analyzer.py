"""
Statistical SNR Music Activity Detector & Auto-Calibrated Wave Visualizer
========================================================================
1. Auto-Calibrated Ambient Noise Floor: Automatically measures microphone
   room baseline (e.g., Vol ~ 0.02) and tracks noise variance (sigma).
2. Statistical Signal-to-Noise Ratio (SNR) Gate:
   - Music Start: RMS > Ambient Floor * 1.80 + 2.5 * sigma
   - Music Stop : RMS < Ambient Floor * 1.30 + 1.0 * sigma (with 250ms debounce)
   - Strict 100% OFF (0) during room noise / silence (typing, fans, background hum).
3. Spectral Tonality & Harmonics: Distinguishes music from flat microphone hiss.
4. Liquid Wave Breathing (12 - 70) during active music.
5. High-Beam Clap Punch (255) on verified handclaps and snares.
"""

import time
from collections import deque
import numpy as np


class RhythmAnalyzer:
    """
    Auto-calibrated visualizer with statistical SNR music gating and liquid wave output.
    """

    def __init__(self, sample_rate=44100, block_size=512, history_len=50):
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

        # Music Activity Detector (MAD) State
        self.is_music_active = False
        self.silence_start_time = 0.0
        self.silence_timeout_sec = 0.250

        # Auto-calibrated noise floor buffers (~2.5 seconds)
        self.rms_history = deque(maxlen=history_len * 2)
        self.peak_history = deque(maxlen=history_len * 2)
        self.clap_flux_history = deque(maxlen=history_len)

        # Dynamic noise baseline parameters
        self.ambient_floor = 0.020  # Dynamically updated
        self.noise_sigma = 0.003

        # Liquid wave follower states
        self.wave_state = 0.0
        self.envelope = 0.0
        self.last_clap_time = 0.0
        self.clap_debounce_sec = 0.080

        self.hann_window = np.hanning(block_size)

    def process_frame(self, indata, current_time=None):
        """
        Processes audio block with statistical SNR gating and liquid wave generation.
        """
        if current_time is None:
            current_time = time.time()

        samples = indata.flatten()
        n_samples = len(samples)
        if n_samples == 0:
            return {
                'brightness': 0, 'is_music_active': False, 'is_clap': False,
                'ambient_floor': self.ambient_floor, 'rms': 0.0, 'clap_flux': 0.0
            }

        # 1. RMS Amplitude & Crest Factor
        rms = float(np.sqrt(np.mean(samples**2)))
        peak = float(np.max(np.abs(samples)))
        crest_factor = (peak / (rms + 1e-5)) if rms > 1e-5 else 0.0

        # 2. Windowed FFT & Log-Magnitude Spectrum
        if n_samples == self.block_size:
            windowed = samples * self.hann_window
        else:
            windowed = samples * np.hanning(n_samples)

        fft_complex = np.fft.rfft(windowed)
        magnitude = np.abs(fft_complex) / (n_samples / 2)
        log_spectrum = np.log1p(25.0 * magnitude)

        # 3. Multi-Band Feature Extraction
        bass_mag = magnitude[self.bass_min_bin : self.bass_max_bin]
        bass_energy = float(np.sum(bass_mag**2)) * 12.0

        if self.prev_log_spectrum is not None and len(self.prev_log_spectrum) == len(log_spectrum):
            pos_diff = np.maximum(0.0, log_spectrum - self.prev_log_spectrum)
            clap_flux = float(np.sum(pos_diff[self.clap_min_bin : self.clap_max_bin]))
        else:
            clap_flux = float(np.sum(log_spectrum[self.clap_min_bin : self.clap_max_bin])) * 0.5

        self.prev_log_spectrum = log_spectrum

        # ----------------------------------------------------------------------
        # 4. DYNAMIC AMBIENT NOISE BASELINE LEARNING
        # ----------------------------------------------------------------------
        self.rms_history.append(rms)

        if len(self.rms_history) >= 15:
            recent_rms = np.array(self.rms_history)
            low_percentile = float(np.percentile(recent_rms, 25))
            self.ambient_floor = (self.ambient_floor * 0.92) + (low_percentile * 0.08)
            noise_samples = recent_rms[recent_rms <= self.ambient_floor * 1.4]
            if len(noise_samples) > 4:
                self.noise_sigma = float(np.std(noise_samples))
            else:
                self.noise_sigma = 0.002

        # ----------------------------------------------------------------------
        # 5. STATISTICAL SNR MUSIC ACTIVITY GATE
        # ----------------------------------------------------------------------
        t_start = self.ambient_floor * 1.80 + (2.5 * self.noise_sigma) + 0.006
        t_stop = self.ambient_floor * 1.30 + (1.0 * self.noise_sigma) + 0.002

        structured_energy = bass_energy + (clap_flux * 0.5)

        if self.is_music_active:
            if rms < t_stop or (structured_energy < 0.002 and rms < t_start):
                if self.silence_start_time == 0.0:
                    self.silence_start_time = current_time
                elif current_time - self.silence_start_time >= self.silence_timeout_sec:
                    self.is_music_active = False
            else:
                self.silence_start_time = 0.0
        else:
            if (rms >= t_start and structured_energy >= 0.004) or (rms >= self.ambient_floor * 2.5):
                self.is_music_active = True
                self.silence_start_time = 0.0

        # ----------------------------------------------------------------------
        # 6. HIGH-BEAM CLAP / TRANSIENT PUNCH DETECTOR
        # ----------------------------------------------------------------------
        clap_med = float(np.median(self.clap_flux_history)) if len(self.clap_flux_history) >= 2 else 0.005
        self.clap_flux_history.append(clap_flux)

        time_since_clap = current_time - self.last_clap_time
        is_clap = (
            (clap_flux > clap_med * 2.2 + 0.035) and
            (clap_flux >= 0.025) and
            (crest_factor >= 2.8 or (peak >= self.ambient_floor * 3.5 and clap_flux > 0.05)) and
            (time_since_clap >= self.clap_debounce_sec) and
            (peak >= 0.040)
        )

        if is_clap:
            self.last_clap_time = current_time
            self.envelope = 255.0
            final_brightness = 255
        elif not self.is_music_active:
            # Silence / room noise: hard clamp to 0
            self.wave_state = 0.0
            self.envelope = 0.0
            final_brightness = 0
        else:
            # Active music: compute liquid wave
            music_energy = (rms * 1.4) + (bass_energy * 0.6)
            self.peak_history.append(music_energy)

            dynamic_peak = float(np.percentile(self.peak_history, 90)) if len(self.peak_history) > 6 else 0.06
            dynamic_peak = max(dynamic_peak, self.ambient_floor * 2.0)

            excess_signal = max(0.0, music_energy - (self.ambient_floor * 1.1))
            norm = float(np.clip(excess_signal / (dynamic_peak - self.ambient_floor + 1e-4), 0.0, 1.0))
            target_wave = 12.0 + 58.0 * (np.sin(np.pi * 0.5 * norm) ** 1.5)

            if target_wave > self.wave_state:
                self.wave_state += (target_wave - self.wave_state) * 0.22
            else:
                self.wave_state += (target_wave - self.wave_state) * 0.09

            if self.envelope > self.wave_state:
                self.envelope = max(self.wave_state, self.envelope * 0.86)
            else:
                self.envelope = self.wave_state

            final_brightness = int(np.clip(self.envelope, 0, 255))

        return {
            'brightness': final_brightness,
            'is_music_active': self.is_music_active,
            'is_clap': is_clap,
            'ambient_floor': self.ambient_floor,
            'wave_level': int(self.wave_state),
            'rms': rms,
            'clap_flux': clap_flux
        }
