"""
Phase-Locked Beat Tracker & Musical Grid Sync Engine
===================================================
Maintains a rock-solid musical tempo grid (BPM + Phase):
- Estimates tempo using Inter-Onset Interval (IOI) autocorrelation & comb scoring.
- Phase-locks an internal metronome oscillator to downbeats and backbeats.
- Holds the rhythm groove through quiet sections, preventing erratic/random flashing.
- Emits clean, definitive beat pulses on 1, 2, 3, 4 downbeats.
"""

import time
from collections import deque
import numpy as np


class PhaseLockedBeatTracker:
    """
    Phase-Locked Loop (PLL) Beat Tracker that locks to musical tempo (65 - 180 BPM).
    """

    def __init__(self, min_bpm=65.0, max_bpm=180.0, default_bpm=120.0):
        self.min_bpm = min_bpm
        self.max_bpm = max_bpm
        self.current_bpm = default_bpm
        self.beat_interval = 60.0 / default_bpm  # Seconds per beat

        # Phase tracking: phase goes from 0.0 to 1.0
        self.last_beat_time = 0.0
        self.phase = 0.0
        self.last_update_time = 0.0

        # Onset event history for tempo estimation (stores (timestamp, weight))
        self.onset_history = deque(maxlen=40)
        self.ioi_history = deque(maxlen=30)
        self.last_onset_time = 0.0

        # Meter tracking (1, 2, 3, 4)
        self.beat_count = 0
        self.confidence = 0.0

        # Candidate tempos (65 to 180 BPM in 1.0 BPM steps)
        self.candidate_bpms = np.arange(min_bpm, max_bpm + 1.0, 1.0)
        self.candidate_intervals = 60.0 / self.candidate_bpms

    def record_onset(self, current_time, weight=1.0, is_strong=False):
        """
        Records a percussive onset (Kick, Clap, Snare) and updates phase alignment.
        """
        if self.last_onset_time > 0:
            delta = current_time - self.last_onset_time
            # Ignore sub-100ms jitter
            if 0.10 <= delta <= 2.0:
                self.ioi_history.append(delta)

        self.last_onset_time = current_time
        self.onset_history.append((current_time, weight))

        # Phase correction: Align anchor if near expected beat
        if self.last_beat_time > 0:
            time_since_beat = current_time - self.last_beat_time
            phase_offset = (time_since_beat / self.beat_interval) % 1.0

            # If near beat point (offset < 0.25 or offset > 0.75)
            if phase_offset > 0.75:
                err = phase_offset - 1.0  # Slightly early
            elif phase_offset < 0.25:
                err = phase_offset        # Slightly late
            else:
                err = 0.0

            if abs(err) > 0:
                correction_gain = 0.35 if is_strong else 0.15
                self.last_beat_time += err * self.beat_interval * correction_gain

        # Periodically update tempo estimate
        self._update_tempo_estimate()

    def _update_tempo_estimate(self):
        """
        Estimates BPM by testing harmonic comb correlation against onset history.
        """
        if len(self.onset_history) < 6:
            return

        onsets = list(self.onset_history)
        times = np.array([t for t, w in onsets])
        weights = np.array([w for t, w in onsets])
        ref_time = times[-1]

        best_score = -1.0
        best_interval = self.beat_interval

        # Comb resonance scoring across candidate tempos
        for T in self.candidate_intervals:
            phases = 2.0 * np.pi * (times - ref_time) / T
            score = float(np.sum(weights * np.cos(phases)))
            if score > best_score:
                best_score = score
                best_interval = T

        if best_score > 0.5:
            target_bpm = 60.0 / best_interval

            # Smooth tempo update (prevents sudden jumping)
            alpha = 0.12
            self.current_bpm = (1.0 - alpha) * self.current_bpm + alpha * target_bpm
            self.beat_interval = 60.0 / self.current_bpm
            self.confidence = float(np.clip(best_score / (np.sum(weights) + 1e-5), 0.0, 1.0))

    def update(self, current_time):
        """
        Advances phase clock and emits steady beat triggers.
        """
        if self.last_update_time == 0.0:
            self.last_update_time = current_time
            self.last_beat_time = current_time
            return False, self.current_bpm, 1

        dt = current_time - self.last_update_time
        self.last_update_time = current_time

        time_since_beat = current_time - self.last_beat_time
        is_beat = False

        if time_since_beat >= self.beat_interval:
            # Advance beat
            self.last_beat_time += self.beat_interval
            # Catch up if delayed
            if current_time - self.last_beat_time >= self.beat_interval:
                self.last_beat_time = current_time

            self.beat_count = (self.beat_count % 4) + 1
            is_beat = True

        self.phase = (current_time - self.last_beat_time) / self.beat_interval

        return is_beat, self.current_bpm, self.beat_count
