"""
Beat-Locked LED Visualizer - Rhythm-Sync + Clap Punch
======================================================
Designed to feel musically tight and visually satisfying:

1. BEAT / KICK ONSET DETECTOR (Sub-Bass Spectral Flux):
   - Tracks sub-bass energy flux (35 - 150 Hz) to detect kicks & drum hits.
   - Produces a sharp high-beam BEAT PULSE (200-255) on every kick/beat onset.
   - Beat-gated envelope: swells bright on hits, breathes smoothly between them.

2. LIQUID BREATHING WAVE (20 - 80):
   - Full-spectrum AGC follower breathes fluidly with the overall song energy.
   - No jitter: heavy low-pass smoothing between beats.

3. HIGH-BEAM CLAP/SNARE PUNCH (255):
   - Instant 100% brightness on sharp mid-frequency transients (claps, snares).
   - Clean 40ms hold before exponential decay back to the wave.

4. FAST ARDUINO ATTACK:
   - Python sends 255 in a single frame on any beat/clap onset.
   - Arduino lerps at 0.6 upward so strike is visible within 10ms.
"""

import time
from collections import deque
import numpy as np


class RhythmAnalyzer:
    """
    Beat-locked LED visualizer with kick onset detection, smooth wave breathing,
    and sharp clap/snare punch at 255.
    """

    def __init__(self, sample_rate=44100, block_size=512, history_len=43):
        self.sample_rate = sample_rate
        self.block_size = block_size
        self.history_len = history_len  # ~1 second of history at 43 blocks/sec

        self.bin_freq = sample_rate / block_size  # ~86.13 Hz per bin

        # --- Frequency Band Bins ---
        # Sub-bass / Kick drum: 35 - 150 Hz
        self.kick_min_bin = max(1, int(35.0 / self.bin_freq))
        self.kick_max_bin = int(150.0 / self.bin_freq) + 1

        # Full bass: 35 - 280 Hz
        self.bass_min_bin = 1
        self.bass_max_bin = max(3, int(280.0 / self.bin_freq) + 1)

        # Mid / snare / clap: 700 - 5000 Hz
        self.mid_min_bin = max(1, int(700.0 / self.bin_freq))
        self.mid_max_bin = int(5000.0 / self.bin_freq) + 1

        # Highs / treble texture: 5000 - 16000 Hz
        self.hi_min_bin = int(5000.0 / self.bin_freq)
        self.hi_max_bin = min(int(16000.0 / self.bin_freq) + 1, block_size // 2)

        # --- Previous frame spectrum for flux computation ---
        self.prev_log_spectrum = None
        self.prev_kick_energy = 0.0

        # --- AGC / Peak tracking ---
        self.noise_floor_history = deque(maxlen=history_len * 3)  # ~3 seconds
        self.peak_history = deque(maxlen=history_len * 2)

        # --- Beat / Kick onset state ---
        self.kick_flux_history = deque(maxlen=history_len)
        self.last_beat_time = 0.0
        self.beat_debounce_sec = 0.120   # Minimum 120ms between beat pulses (~max 500 BPM safety)
        self.beat_hold_frames = 0         # Frames to hold beat brightness before decay

        # --- Clap / snare state ---
        self.clap_flux_history = deque(maxlen=history_len)
        self.last_clap_time = 0.0
        self.clap_debounce_sec = 0.090   # 90ms clap debounce

        # --- Envelope state ---
        self.wave_state = 0.0    # Background breathing level (20-80)
        self.envelope = 0.0      # Current smoothed output brightness

        self.hann_window = np.hanning(block_size)

    def process_frame(self, indata, current_time=None):
        """
        Main processing loop. Returns brightness 0-255 and event flags.
        """
        if current_time is None:
            current_time = time.time()

        samples = indata.flatten()
        n_samples = len(samples)

        if n_samples == 0:
            self.envelope *= 0.85
            self.wave_state *= 0.85
            return self._result(0, False, False)

        # ------------------------------------------------------------------
        # 1. TIME DOMAIN FEATURES
        # ------------------------------------------------------------------
        rms = float(np.sqrt(np.mean(samples ** 2)))
        peak = float(np.max(np.abs(samples)))
        crest_factor = peak / (rms + 1e-6)

        # Hard digital silence gate
        if rms < 0.0008:
            self.wave_state *= 0.82
            self.envelope *= 0.82
            self.prev_log_spectrum = None
            return self._result(int(self.envelope), False, False, rms=rms)

        # ------------------------------------------------------------------
        # 2. WINDOWED FFT
        # ------------------------------------------------------------------
        w = self.hann_window if n_samples == self.block_size else np.hanning(n_samples)
        fft_c = np.fft.rfft(samples * w)
        mag = np.abs(fft_c) / (n_samples / 2)
        log_mag = np.log1p(20.0 * mag)

        # ------------------------------------------------------------------
        # 3. MULTI-BAND ENERGY
        # ------------------------------------------------------------------
        kick_mag = mag[self.kick_min_bin : self.kick_max_bin]
        kick_energy = float(np.sum(kick_mag ** 2))

        bass_mag_arr = mag[self.bass_min_bin : self.bass_max_bin]
        bass_energy = float(np.sum(bass_mag_arr ** 2)) * 10.0

        mid_mag_arr = mag[self.mid_min_bin : self.mid_max_bin]
        mid_energy = float(np.sum(mid_mag_arr ** 2)) * 5.0

        hi_mag_arr = mag[self.hi_min_bin : self.hi_max_bin]
        hi_energy = float(np.sum(hi_mag_arr ** 2)) * 3.0

        # ------------------------------------------------------------------
        # 4. SPECTRAL FLUX (frame-to-frame positive change = onset signal)
        # ------------------------------------------------------------------
        if self.prev_log_spectrum is not None and len(self.prev_log_spectrum) == len(log_mag):
            pos_diff = np.maximum(0.0, log_mag - self.prev_log_spectrum)
            kick_flux = float(np.sum(pos_diff[self.kick_min_bin : self.kick_max_bin]))
            clap_flux = float(np.sum(pos_diff[self.mid_min_bin : self.mid_max_bin]))
        else:
            kick_flux = 0.0
            clap_flux = 0.0

        self.prev_log_spectrum = log_mag

        # ------------------------------------------------------------------
        # 5. ADAPTIVE NOISE FLOOR (AGC)
        # ------------------------------------------------------------------
        self.noise_floor_history.append(rms)
        self.kick_flux_history.append(kick_flux)
        self.clap_flux_history.append(clap_flux)

        noise_floor = float(np.percentile(self.noise_floor_history, 12)) if len(self.noise_floor_history) > 8 else 0.003

        # ------------------------------------------------------------------
        # 6. KICK / BEAT ONSET DETECTION
        # Beat fires when sub-bass flux spikes well above its rolling median
        # AND raw kick energy is high enough (ruling out mic noise).
        # ------------------------------------------------------------------
        kick_med = float(np.median(self.kick_flux_history)) if len(self.kick_flux_history) >= 4 else 0.001
        kick_std = float(np.std(self.kick_flux_history)) if len(self.kick_flux_history) >= 4 else 0.001

        time_since_beat = current_time - self.last_beat_time
        is_beat = (
            kick_flux > kick_med + 2.5 * kick_std + 0.008 and   # Significant flux spike
            kick_energy > max(noise_floor ** 2 * 3, 0.0002) and  # Sufficient raw energy
            time_since_beat >= self.beat_debounce_sec
        )

        # ------------------------------------------------------------------
        # 7. CLAP / SNARE ONSET DETECTION
        # High crest factor + strong mid-frequency flux = sharp transient.
        # ------------------------------------------------------------------
        clap_med = float(np.median(self.clap_flux_history)) if len(self.clap_flux_history) >= 4 else 0.005
        clap_std = float(np.std(self.clap_flux_history)) if len(self.clap_flux_history) >= 4 else 0.002

        time_since_clap = current_time - self.last_clap_time
        is_clap = (
            clap_flux > clap_med + 2.8 * clap_std + 0.015 and   # Sharp mid flux spike
            (crest_factor >= 2.5 or peak >= 0.06) and             # Transient character
            peak >= 0.025 and
            time_since_clap >= self.clap_debounce_sec
        )

        if is_beat:
            self.last_beat_time = current_time
        if is_clap:
            self.last_clap_time = current_time

        # ------------------------------------------------------------------
        # 8. SMOOTH BREATHING WAVE (20 - 80, follows full-spectrum energy)
        # ------------------------------------------------------------------
        reactive = (rms * 1.2) + (bass_energy * 0.5) + (mid_energy * 0.25) + (hi_energy * 0.15)
        self.peak_history.append(reactive)
        dynamic_peak = float(np.percentile(self.peak_history, 88)) if len(self.peak_history) > 8 else 0.06
        dynamic_peak = max(dynamic_peak, noise_floor * 2 + 0.008)

        excess = max(0.0, reactive - noise_floor)
        norm = float(np.clip(excess / (dynamic_peak - noise_floor + 1e-5), 0.0, 1.0))
        target_wave = 20.0 + 60.0 * (np.sin(np.pi * 0.5 * norm) ** 1.2)

        # Tight smoother: faster attack, slower release (reduces jitter)
        alpha_up = 0.28
        alpha_down = 0.06   # Very slow decay = smooth, no jitter between beats
        if target_wave > self.wave_state:
            self.wave_state += (target_wave - self.wave_state) * alpha_up
        else:
            self.wave_state += (target_wave - self.wave_state) * alpha_down

        # ------------------------------------------------------------------
        # 9. BEAT-GATED ENVELOPE COMBINATOR
        # Priority: Clap (255) > Beat Pulse (200-240) > Wave Breathing (20-80)
        # ------------------------------------------------------------------
        if is_clap:
            # Instant max strike for clap/snare
            self.envelope = 255.0
            final_brightness = 255
        elif is_beat:
            # Sharp beat pulse: jump to 200-240 based on kick energy
            kick_strength = float(np.clip(kick_energy / (dynamic_peak * 0.3 + 1e-5), 0.0, 1.0))
            beat_brightness = 200.0 + 55.0 * kick_strength
            self.envelope = beat_brightness
            final_brightness = int(beat_brightness)
        else:
            # Smooth decay from punch / beat back into wave
            if self.envelope > self.wave_state:
                # Fast decay after clap/beat punch
                self.envelope = max(self.wave_state, self.envelope * 0.84)
            else:
                self.envelope = self.wave_state
            final_brightness = int(np.clip(self.envelope, 0, 255))

        return {
            'brightness': final_brightness,
            'is_clap': is_clap,
            'is_beat': is_beat,
            'wave_level': int(self.wave_state),
            'rms': rms,
            'kick_flux': kick_flux,
            'clap_flux': clap_flux,
            'bass_energy': bass_energy
        }

    def _result(self, brightness, is_clap, is_beat, rms=0.0):
        return {
            'brightness': brightness, 'is_clap': is_clap, 'is_beat': is_beat,
            'wave_level': int(self.wave_state), 'rms': rms,
            'kick_flux': 0.0, 'clap_flux': 0.0, 'bass_energy': 0.0
        }
