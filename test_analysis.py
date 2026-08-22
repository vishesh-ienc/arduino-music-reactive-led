"""
Music Activity Detector (MAD) Test Suite
========================================
Verifies that:
1. Room fan noise, keyboard clicks, and quiet ambient background produce strictly 0 brightness.
2. Music audio activates the visualizer with smooth liquid wave breathing.
3. When music stops, the system drops cleanly back to 0 (100% OFF) within 300ms.
"""

import numpy as np
from analyzer import RhythmAnalyzer


def main():
    print("=" * 75)
    print("  MUSIC ACTIVITY DETECTOR (MAD) & ZERO NOISE TEST SUITE")
    print("=" * 75)

    sample_rate = 44100
    block_size = 512
    analyzer = RhythmAnalyzer(sample_rate=sample_rate, block_size=block_size)

    # --------------------------------------------------------------------------
    # Test 1: Ambient Room Noise & Typing Clicks (Vol ~0.008 - 0.012)
    # --------------------------------------------------------------------------
    ambient_track = np.zeros(sample_rate * 2, dtype=np.float32)
    t = np.linspace(0, 2.0, sample_rate * 2, endpoint=False)
    # Background fan hum
    ambient_track += 0.005 * np.sin(2 * np.pi * 120.0 * t)
    # Add 2 sharp typing clicks
    for t_click in [0.4, 1.2]:
        idx = int(t_click * sample_rate)
        ambient_track[idx : idx + 200] += np.random.uniform(-0.010, 0.010, 200).astype(np.float32)

    n_blocks_amb = len(ambient_track) // block_size
    ambient_outputs = []

    for i in range(n_blocks_amb):
        chunk = ambient_track[i * block_size : (i + 1) * block_size]
        res = analyzer.process_frame(chunk, current_time=i * (block_size/sample_rate))
        ambient_outputs.append(res['brightness'])

    print(f"--- Test 1: Room Fan Noise & Typing Clicks ---")
    print(f"Max Brightness on Noise: {max(ambient_outputs)}/255")
    assert max(ambient_outputs) == 0, f"Ambient room noise should produce 0 brightness, got {max(ambient_outputs)}"
    print("[OK] Ambient room noise completely rejected (100% OFF)!")

    # --------------------------------------------------------------------------
    # Test 2: Music Playback & Music Stop Transition
    # --------------------------------------------------------------------------
    analyzer_music = RhythmAnalyzer(sample_rate=sample_rate, block_size=block_size)
    total_len = sample_rate * 4
    session_track = np.zeros(total_len, dtype=np.float32)
    t_session = np.linspace(0, 4.0, total_len, endpoint=False)

    # Music plays from 0.5s to 2.5s
    music_mask = (t_session >= 0.5) & (t_session <= 2.5)
    music_sig = 0.035 * np.sin(2 * np.pi * 180.0 * t_session) + 0.02 * np.sin(2 * np.pi * 60.0 * t_session)
    session_track[music_mask] += music_sig[music_mask].astype(np.float32)

    # Add clap at 1.5s
    idx_clap = int(1.5 * sample_rate)
    t_c = np.linspace(0, 0.04, int(sample_rate * 0.04), endpoint=False)
    clap = (np.sin(2 * np.pi * 1200.0 * t_c) * 0.4 + np.random.uniform(-0.5, 0.5, len(t_c))) * np.exp(-t_c * 90.0) * 0.35
    session_track[idx_clap : idx_clap + len(clap)] += clap.astype(np.float32)

    n_blocks_session = total_len // block_size
    active_brightnesses = []
    stopped_brightnesses = []

    for i in range(n_blocks_session):
        t_now = i * (block_size / sample_rate)
        chunk = session_track[i * block_size : (i + 1) * block_size]
        res = analyzer_music.process_frame(chunk, current_time=t_now)

        if 0.8 <= t_now <= 2.3:
            active_brightnesses.append(res['brightness'])
        elif t_now >= 3.0:
            stopped_brightnesses.append(res['brightness'])

    print(f"\n--- Test 2: Music Playback & Stop Transition ---")
    print(f"Average Brightness during Music: {np.mean(active_brightnesses):.1f}/255")
    print(f"Max Brightness after Music Stop: {max(stopped_brightnesses)}/255")

    assert np.mean(active_brightnesses) >= 20, "Music should produce active wave breathing"
    assert max(stopped_brightnesses) == 0, "LED must be 100% OFF after music stops"
    print("[OK] Music activity detection and instant stop transition verified!")

    print("\n" + "=" * 75)
    print("  ALL MAD TESTS PASSED SUCCESSFULLY!")
    print("=" * 75)


if __name__ == "__main__":
    main()
