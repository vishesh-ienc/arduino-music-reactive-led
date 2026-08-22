"""
Statistical SNR Music Activity Detector Test Suite
==================================================
Tests `RhythmAnalyzer` against realistic laptop microphone ambient noise (Vol ~0.020):
1. Verifies that ambient room noise at Vol ~0.020 produces strictly 0 brightness.
2. Verifies that music playing at Vol ~0.040 activates liquid wave breathing.
3. Verifies that handclaps produce peak 255 brightness.
"""

import numpy as np
from analyzer import RhythmAnalyzer


def main():
    print("=" * 75)
    print("  STATISTICAL SNR & NOISE FLOOR AUTO-CALIBRATION TEST")
    print("=" * 75)

    sample_rate = 44100
    block_size = 512
    analyzer = RhythmAnalyzer(sample_rate=sample_rate, block_size=block_size)

    # --------------------------------------------------------------------------
    # Test 1: Laptop Microphone Baseline Ambient Noise (Vol ~0.020 - 0.024)
    # --------------------------------------------------------------------------
    total_len = sample_rate * 3
    t = np.linspace(0, 3.0, total_len, endpoint=False)
    # Laptop cooling fan + motherboard electrical noise + room acoustics (~0.020 RMS)
    noisy_silence = 0.020 * np.sin(2 * np.pi * 120.0 * t) + np.random.uniform(-0.012, 0.012, total_len).astype(np.float32)

    n_blocks_noise = total_len // block_size
    noise_brightnesses = []

    for i in range(n_blocks_noise):
        chunk = noisy_silence[i * block_size : (i + 1) * block_size]
        res = analyzer.process_frame(chunk, current_time=i * (block_size/sample_rate))
        if i > 25:  # After initial noise floor calibration
            noise_brightnesses.append(res['brightness'])

    print(f"--- Test 1: Laptop Mic Noise Floor (Vol ~0.020) ---")
    print(f"Calibrated Ambient Floor: {analyzer.ambient_floor:.4f}")
    print(f"Max Brightness on Noise : {max(noise_brightnesses)}/255")
    assert max(noise_brightnesses) == 0, f"Laptop mic noise must produce 0 brightness, got {max(noise_brightnesses)}"
    print("[OK] Laptop microphone noise floor successfully rejected (100% OFF)!")

    # --------------------------------------------------------------------------
    # Test 2: Music Playback above Noise Floor (Vol ~0.045)
    # --------------------------------------------------------------------------
    music_track = np.copy(noisy_silence)
    # Add music playback from 1.0s to 2.5s
    music_mask = (t >= 1.0) & (t <= 2.5)
    music_sig = 0.035 * np.sin(2 * np.pi * 220.0 * t) + 0.025 * np.sin(2 * np.pi * 65.0 * t)
    music_track[music_mask] += music_sig[music_mask].astype(np.float32)

    # Add clap at 1.8s
    idx_clap = int(1.8 * sample_rate)
    t_c = np.linspace(0, 0.04, int(sample_rate * 0.04), endpoint=False)
    clap = (np.sin(2 * np.pi * 1200.0 * t_c) * 0.5 + np.random.uniform(-0.5, 0.5, len(t_c))) * np.exp(-t_c * 90.0) * 0.40
    music_track[idx_clap : idx_clap + len(clap)] += clap.astype(np.float32)

    analyzer_m = RhythmAnalyzer(sample_rate=sample_rate, block_size=block_size)
    active_levels = []
    clap_punched = False

    for i in range(n_blocks_noise):
        t_now = i * (block_size / sample_rate)
        chunk = music_track[i * block_size : (i + 1) * block_size]
        res = analyzer_m.process_frame(chunk, current_time=t_now)

        if 1.2 <= t_now <= 2.3:
            active_levels.append(res['brightness'])
            if res['is_clap']:
                clap_punched = True

    print(f"\n--- Test 2: Music Playback (Vol ~0.045) ---")
    print(f"Average Active Wave Level : {np.mean(active_levels):.1f}/255")
    print(f"Max Brightness on Clap    : {max(active_levels)}/255")
    print(f"Clap Punch Triggered      : {clap_punched}")

    assert np.mean(active_levels) >= 20, "Music should activate wave breathing"
    assert max(active_levels) == 255, "Clap should punch to 255"
    print("[OK] Music activity and clap punch verified above noisy baseline!")

    print("\n" + "=" * 75)
    print("  ALL STATISTICAL SNR TESTS PASSED SUCCESSFULLY!")
    print("=" * 75)


if __name__ == "__main__":
    main()
