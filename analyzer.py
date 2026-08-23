"""
Flowing Wave + Clap Flash Visualizer
=====================================
Two things, done well:

1. FLOWING WAVE (20 - 90):
   - Tracks RMS volume and full-spectrum energy with a smooth, continuous
     sinusoidal follower that breathes in and out with the music.
   - Uses AGC so it adapts to your mic level automatically.
   - Zero jitter: heavy smoothing so the wave only moves with real energy.

2. CLAP FLASH (255):
   - Detects sharp transients (claps, snares) via mid-frequency spectral flux.
   - Instant 255 flash, then smooth exponential decay back into the wave.
"""

import time
from collections import deque
import numpy as np


class RhythmAnalyzer:

    def __init__(self, sample_rate=44100, block_size=512, history_len=43):
        self.sample_rate = sample_rate
        self.block_size = block_size
        self.bin_freq = sample_rate / block_size  # ~86 Hz per bin

        # Clap / snare band: 600 Hz - 6000 Hz
        self.clap_lo = max(1, int(600.0 / self.bin_freq))
        self.clap_hi = int(6000.0 / self.bin_freq) + 1

        # AGC history buffers (covers ~3 seconds at 43 blocks/sec)
        self.rms_history    = deque(maxlen=history_len * 3)
        self.energy_history = deque(maxlen=history_len * 3)
        self.clap_history   = deque(maxlen=history_len)

        # Smooth wave follower state
        self.wave = 0.0       # Current background wave level (20-90)
        self.env  = 0.0       # Output envelope (includes clap flash decay)

        # Clap state
        self.last_clap_time    = 0.0
        self.clap_debounce     = 0.100    # 100ms minimum between claps
        self.prev_log_spectrum = None

        self.hann = np.hanning(block_size)

    def process_frame(self, indata, current_time=None):
        if current_time is None:
            current_time = time.time()

        samples = indata.flatten()
        n = len(samples)

        # ── RMS ───────────────────────────────────────────────────────────────
        rms = float(np.sqrt(np.mean(samples ** 2)))

        # Hard silence: decay and return
        if rms < 0.001:
            self.wave *= 0.88
            self.env  *= 0.88
            self.prev_log_spectrum = None
            return self._out(int(self.env), False, rms)

        # ── FFT ───────────────────────────────────────────────────────────────
        win = self.hann if n == self.block_size else np.hanning(n)
        mag = np.abs(np.fft.rfft(samples * win)) / (n / 2)
        log_mag = np.log1p(20.0 * mag)

        # ── CLAP FLUX (mid-band positive spectral change) ─────────────────────
        if self.prev_log_spectrum is not None and len(self.prev_log_spectrum) == len(log_mag):
            flux = float(np.sum(np.maximum(0.0, log_mag[self.clap_lo:self.clap_hi]
                                           - self.prev_log_spectrum[self.clap_lo:self.clap_hi])))
        else:
            flux = 0.0
        self.prev_log_spectrum = log_mag

        # ── AGC: adaptive noise floor + peak ──────────────────────────────────
        # Use all-band energy as the reactive signal
        energy = rms + float(np.sum(mag ** 2)) * 8.0

        self.rms_history.append(rms)
        self.energy_history.append(energy)
        self.clap_history.append(flux)

        noise = float(np.percentile(self.rms_history,    10)) if len(self.rms_history) > 8    else 0.003
        peak  = float(np.percentile(self.energy_history, 90)) if len(self.energy_history) > 8 else 0.06
        peak  = max(peak, noise * 3 + 0.005)

        # ── SMOOTH FLOWING WAVE (20 - 90) ─────────────────────────────────────
        # Normalize signal above noise floor to [0, 1]
        norm = float(np.clip((energy - noise) / (peak - noise + 1e-5), 0.0, 1.0))
        # Raised cosine maps 0→1 to a nice curved wave shape
        target = 20.0 + 70.0 * (np.sin(np.pi * 0.5 * norm) ** 1.2)

        # Asymmetric smoother: rise a bit faster than fall for musical feel
        if target > self.wave:
            self.wave += (target - self.wave) * 0.25   # Swell
        else:
            self.wave += (target - self.wave) * 0.07   # Slow decay = continuous flow

        # ── CLAP DETECTION ────────────────────────────────────────────────────
        clap_med = float(np.median(self.clap_history)) if len(self.clap_history) >= 4 else 0.005
        clap_std = float(np.std(self.clap_history))    if len(self.clap_history) >= 4 else 0.002
        peak_amp = float(np.max(np.abs(samples)))

        time_since = current_time - self.last_clap_time
        is_clap = (
            flux > clap_med + 3.0 * clap_std + 0.018 and   # Clear spike above baseline
            flux >= 0.015 and                                # Minimum flux magnitude
            peak_amp >= 0.025 and                            # Actual loud transient
            time_since >= self.clap_debounce
        )

        if is_clap:
            self.last_clap_time = current_time
            self.env = 255.0
            final = 255
        else:
            # Decay envelope back into the wave smoothly
            if self.env > self.wave:
                self.env = max(self.wave, self.env * 0.82)
            else:
                self.env = self.wave
            final = int(np.clip(self.env, 0, 255))

        return self._out(final, is_clap, rms, flux=flux)

    def _out(self, brightness, is_clap, rms, flux=0.0):
        return {
            'brightness': brightness,
            'is_clap':    is_clap,
            'wave_level': int(self.wave),
            'rms':        rms,
            'clap_flux':  flux,
        }
