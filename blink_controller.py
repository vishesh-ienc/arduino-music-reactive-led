"""
LED Blinking Speed Controller - Milestone 3
===========================================
This module maps rhythmic activity and transient events into a target LED
blinking interval (milliseconds) and equivalent tempo (BPM).

How It Works:
-------------
1. Inter-Onset Interval (IOI) Tracking:
   - When a transient attack (hit/clap/drum) is detected, we calculate the time (delta_t)
     since the previous hit.
   - If delta_t is within a valid musical range (250ms - 1500ms, i.e. 40 - 240 BPM),
     we update a smoothed moving average of the tempo.

2. Activity-Driven Flow Scaling:
   - When continuous rhythm activity/flux is high (intense music/drum fills), the
     blinking interval is scaled down proportionally to increase blink rate.
   - In the absence of rhythmic hits, the interval smoothly decays back towards
     an idle resting pace (e.g. 60 BPM / 1000ms).

3. Direct Hit Triggering & Phase Pacing:
   - If a distinct transient occurs, a blink pulse triggers immediately (so every
     clap or drum hit triggers an instant blink).
   - If no new hit arrives, the controller paces blinks automatically at the
     calculated target interval.
"""

from collections import deque
import numpy as np


class BlinkSpeedController:
    """
    Translates rhythm metrics into an adaptive target blinking interval (ms) and BPM.
    """

    def __init__(
        self,
        min_interval_ms=250.0,   # Max speed limit: 240 BPM (250 ms)
        max_interval_ms=1500.0,  # Min speed limit: 40 BPM (1500 ms)
        default_interval_ms=1000.0,  # Default idle resting pace: 60 BPM (1000 ms)
        smoothing_alpha=0.6      # Moving average weight for tempo tracking (0.0 to 1.0)
    ):
        self.min_interval_ms = float(min_interval_ms)
        self.max_interval_ms = float(max_interval_ms)
        self.default_interval_ms = float(default_interval_ms)
        self.smoothing_alpha = float(smoothing_alpha)

        # Current estimated tempo interval in milliseconds
        self.current_interval_ms = self.default_interval_ms

        # Timing and state variables
        self.last_hit_time_ms = None
        self.last_blink_time_ms = 0.0
        self.blink_hold_duration_ms = 80.0  # Duration the virtual LED stays 'ON' during a pulse

        # History of recent inter-hit intervals
        self.interval_history = deque(maxlen=6)

    def update(self, rhythm_metrics, current_time_ms):
        """
        Updates the target blinking rate based on current rhythm metrics.

        Parameters:
        - rhythm_metrics: dict from RhythmAnalyzer containing 'rhythm_score', 'is_transient', 'rms'
        - current_time_ms: Current timestamp in milliseconds.

        Returns:
        - dict containing:
            'target_interval_ms': Blinking period in milliseconds
            'target_bpm': Equivalent blinks per minute
            'led_state': Boolean True if virtual LED is currently ON, False if OFF
            'blink_triggered': Boolean True if a new blink pulse initiated this frame
        """
        is_transient = rhythm_metrics.get('is_transient', False)
        rhythm_score = rhythm_metrics.get('rhythm_score', 0.0)
        rms = rhythm_metrics.get('rms', 0.0)

        blink_triggered = False

        # ----------------------------------------------------------------------
        # 1. Process Transient Hits & Update Inter-Onset Interval (IOI)
        # ----------------------------------------------------------------------
        if is_transient:
            if self.last_hit_time_ms is not None:
                delta_t = current_time_ms - self.last_hit_time_ms

                # Check if hit interval falls within a plausible musical tempo (250ms - 2000ms)
                if self.min_interval_ms <= delta_t <= 2000.0:
                    self.interval_history.append(delta_t)
                    
                    # Compute median of recent hit intervals to reject noise outliers
                    median_ioi = float(np.median(self.interval_history))
                    
                    # Smoothly update the current interval
                    self.current_interval_ms = (
                        self.smoothing_alpha * self.current_interval_ms +
                        (1.0 - self.smoothing_alpha) * median_ioi
                    )

            self.last_hit_time_ms = current_time_ms
            # Every distinct hit triggers an immediate blink pulse!
            blink_triggered = True
            self.last_blink_time_ms = current_time_ms

        else:
            # ------------------------------------------------------------------
            # 2. Idle Decay: If no hits for > 2.5 seconds, decay toward resting rate
            # ------------------------------------------------------------------
            if self.last_hit_time_ms is not None:
                time_since_hit = current_time_ms - self.last_hit_time_ms
                if time_since_hit > 2500.0:
                    # Slowly drift toward default resting interval
                    decay_rate = 0.02
                    self.current_interval_ms = (
                        (1.0 - decay_rate) * self.current_interval_ms +
                        decay_rate * self.default_interval_ms
                    )

        # ----------------------------------------------------------------------
        # 3. Dynamic Activity Modulation
        # ----------------------------------------------------------------------
        # High rhythmic density/flow slightly shortens the interval for responsiveness
        activity_speedup = 1.0 - (0.25 * rhythm_score)
        effective_interval_ms = self.current_interval_ms * activity_speedup

        # Enforce safety limits
        effective_interval_ms = float(np.clip(
            effective_interval_ms,
            self.min_interval_ms,
            self.max_interval_ms
        ))

        # ----------------------------------------------------------------------
        # 4. Automatic Rhythm Pacing (Periodic Blink Trigger)
        # ----------------------------------------------------------------------
        # If time since last blink exceeds effective interval, trigger periodic pulse
        time_since_blink = current_time_ms - self.last_blink_time_ms
        if time_since_blink >= effective_interval_ms:
            blink_triggered = True
            self.last_blink_time_ms = current_time_ms

        # Virtual LED state: ON during blink pulse window, OFF otherwise
        led_state = (current_time_ms - self.last_blink_time_ms) <= self.blink_hold_duration_ms

        # Calculate BPM equivalent
        target_bpm = 60000.0 / effective_interval_ms if effective_interval_ms > 0 else 60.0

        return {
            'target_interval_ms': effective_interval_ms,
            'target_bpm': target_bpm,
            'led_state': led_state,
            'blink_triggered': blink_triggered
        }
