"""
Music Activity Detector (MAD) & Liquid Wave Visualizer
======================================================
1. Music Activity Detector (MAD):
   - Adaptive Room Noise Floor Calibration (learns ambient room baseline).
   - Hysteresis Schmitt Trigger (T_start vs T_stop with 250ms debounce).
   - Multi-Band Coherence Check (requires structured musical energy).
   - Strict Zero Output: 100% OFF (0) when music is stopped (typing/fans ignored).
2. Liquid Wave Breathing:
   - Silky sinusoidal wave follower (12 - 70) during active music.
3. High-Beam Clap Punch:
   - Instant 100% explosion (255) on handclaps and snares.
"""

import time
from collections import deque
import numpy as np


class RhythmAnalyzer:
    """
    Discriminates real music from room ambient noise and produces liquid wave visuals.
    """

    def __init__(self, sample_rate=44100, block_size=512, history_len=40):
        self.sample_rate = sample_rate
        self.block_size = block_size
        self.history_len = history_len

        self.bin_freq = sample_rate / block_size  # ~86.13 Hz per bin

        # Frequency Band Bins (512-sample FFT):
        # 1. Bass / Low: 35 Hz - 280 Hz (bins 1 to 4)
        self.bass_min_bin = 1
        self.bass_max_bin = max(3, int(280.0 / self.bin_freq) + 1)

        # 2. Clap / Snare Mid: 800 Hz - 4500 Hz (bins 9 to 53)
        self.clap_min_bin = int(800.0 / self.bin_freq)
        self.clap_max_bin = int(4500.0 / self.bin_freq) + 1

        # State tracking
        self.prev_log_spectrum = None

        # Music Activity Detector (MAD) state
        self.is_music_active = False
        self.silence_start_time = 0.0
        self.silence_timeout_sec = 0.250  # 250ms silence drops active music state

        # Rolling history buffers for noise floor and peak learning (~2 seconds)
        self.noise_floor_history = deque(maxlen=history_len * 2)
        self.peak_history = deque(maxlen=history_len * 2)
        self.clap_flux_history = deque(maxlen=history_len)

        # Liquid wave follower states
        self.wave_state = 0.0
        self.envelope = 0.0
        self.last_clap_time = 0.0
        self.clap_debounce_sec = 0.080

        self.hann_window = np.hanning(block_size)

    def process_frame(self, indata, current_time=None):
        """
        Processes audio block, evaluates Music Activity Detector (MAD), and returns brightness.
        """
        if current_time is None:
            current_time = time.time()

        samples = indata.flatten()
        n_samples = len(samples)
        if n_samples == 0:
            return {
                'brightness': 0, 'is_music_active': False, 'is_clap': False,
                'wave_level': 0, 'rms': 0.0, 'clap_flux': 0.0
            }

        # 1. RMS Amplitude & Crest Factor
        rms = float(np.sqrt(np.mean(samples**2)))
        peak = float(np.max(np.abs(samples)))
        crest_factor = (peak / (rms + 1e-5)) if rms > 1e-5 else 0.0

        # 2. Windowed FFT Spectrum
        if n_samples == self.block_size:
            windowed = samples * self.hann_window
        else:
            windowed = samples * np.hanning(n_samples)

        fft_complex = np.fft.rfft(windowed)
        magnitude = np.abs(fft_complex) / (n_samples / 2)
        log_spectrum = np.log1p(25.0 * magnitude)

        # 3. Frequency Band Extraction
        bass_mag = magnitude[self.bass_min_bin : self.bass_max_bin]
        bass_energy = float(np.sum(bass_mag**2)) * 10.0

        if self.prev_log_spectrum is not None and len(self.prev_log_spectrum) == len(log_spectrum):
            pos_diff = np.maximum(0.0, log_spectrum - self.prev_log_spectrum)
            clap_flux = float(np.sum(pos_diff[self.clap_min_bin : self.clap_max_bin]))
        else:
            clap_flux = float(np.sum(log_spectrum[self.clap_min_bin : self.clap_max_bin])) * 0.5

        self.prev_log_spectrum = log_spectrum

        # ----------------------------------------------------------------------
        # 4. MUSIC ACTIVITY DETECTOR (MAD) WITH HYSTERESIS
        # ----------------------------------------------------------------------
        self.noise_floor_history.append(rms)
        ambient_noise = float(np.percentile(self.noise_floor_history, 20)) if len(self.noise_floor_history) > 6 else 0.004

        # Adaptive thresholds
        t_start = max(0.012, ambient_noise * 2.0)
        t_stop = max(0.007, ambient_noise * 1.35)

        structured_energy = bass_energy + clap_flux

        if self.is_music_active:
            # Check if music has stopped
            if rms < t_stop or structured_energy < 0.001:
                if self.silence_start_time == 0.0:
                    self.silence_start_time = current_time
                elif current_time - self.silence_start_time >= self.silence_timeout_sec:
                    self.is_music_active = False
            else:
                self.silence_start_time = 0.0
        else:
            # Check if music has started (must exceed start threshold + have structured energy)
            if rms >= t_start and (structured_energy >= 0.003 or rms >= 0.020):
                self.is_music_active = True
                self.silence_start_time = 0.0

        # ----------------------------------------------------------------------
        # 5. CLAP / TRANSIENT PUNCH DETECTOR
        # ----------------------------------------------------------------------
        clap_med = float(np.median(self.clap_flux_history)) if len(self.clap_flux_history) >= 2 else 0.005
        self.clap_flux_history.append(clap_flux)

        time_since_clap = current_time - self.last_clap_time
        is_clap = (
            (clap_flux > clap_med * 2.0 + 0.025) and
            (clap_flux >= 0.020) and
            (crest_factor >= 2.3 or clap_flux > 0.05) and
            (time_since_clap >= self.clap_debounce_sec) and
            (rms >= 0.010)
        )

        if is_clap:
            self.last_clap_time = current_time
            self.envelope = 255.0

        # ----------------------------------------------------------------------
        # 6. OUTPUT BRIGHTNESS MAPPING (ZERO IN SILENCE)
        # ----------------------------------------------------------------------
        if not self.is_music_active and not is_clap:
            # Hard collapse to absolute 0 in silence
            self.wave_state = 0.0
            self.envelope = max(0.0, self.envelope * 0.70)
            final_brightness = int(self.envelope) if self.envelope > 2.0 else 0
        else:
            # Music is active: run liquid sinusoidal wave
            music_energy = (rms * 1.5) + (bass_energy * 0.5)
            self.peak_history.append(music_energy)

            dynamic_peak = float(np.percentile(self.peak_history, 90)) if len(self.peak_history) > 6 else 0.06
            dynamic_peak = max(dynamic_peak, 0.015)

            norm = float(np.clip((music_energy - ambient_noise) / (dynamic_peak + 1e-4), 0.0, 1.0))
            target_wave = 12.0 + 58.0 * (np.sin(np.pi * 0.5 * norm) ** 1.5)

            # Smooth asymmetrical wave lerp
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
            'wave_level': int(self.wave_state),
            'rms': rms,
            'clap_flux': clap_flux
        }
