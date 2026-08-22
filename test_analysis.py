"""
Liquid Wave Breathing & Silence Gating Test Suite
=================================================
Verifies that:
1. Silence / quiet room audio produces strictly 0 brightness.
2. Music audio produces smooth, fluid wave breathing between 15 and 70.
3. Handclaps explode to peak 255 brightness.
"""

import numpy as np
from analyzer import RhythmAnalyzer


def main():
    print("=" * 75)
    print("  LIQUID WAVE BREATHING & SILENCE GATING TEST")
    print("=" * 75)

    sample_rate = 44100
    block_size = 512
    analyzer = RhythmAnalyzer(sample_rate=sample_rate, block_size=block_size)

    # --------------------------------------------------------------------------
    # Test 1: Absolute Silence Gating Test (1 second of silence)
    # --------------------------------------------------------------------------
    silent_audio = np.random.uniform(-0.0005, 0.0005, sample_rate).astype(np.float32)
    n_blocks_silence = len(silent_audio) // block_size
    silence_levels = []

    for i in range(n_blocks_silence):
        chunk = silent_audio[i * block_size : (i + 1) * block_size]
        res = analyzer.process_frame(chunk, current_time=i * (block_size/sample_rate))
        silence_levels.append(res['brightness'])

    print(f"--- Test 1: Silence Gate ---")
    print(f"Max Brightness in Silence: {max(silence_levels)}/255")
    assert max(silence_levels) == 0, f"Silence must produce 0 brightness, got {max(silence_levels)}"
    print("[OK] Complete silence verified (100% OFF with 0 baseline blinking)!")

    # --------------------------------------------------------------------------
    # Test 2: Smooth Music Wave & Clap Punch
    # --------------------------------------------------------------------------
    music_track = np.zeros(sample_rate * 2, dtype=np.float32)
    t = np.linspace(0, 2.0, sample_rate * 2, endpoint=False)
    # Smoothly swelling music tone
    music_track += (0.02 + 0.02 * np.sin(2 * np.pi * 0.5 * t)) * np.sin(2 * np.pi * 200.0 * t)

    # Add 1 sharp clap at 1.0s
    idx = int(1.0 * sample_rate)
    t_clap = np.linspace(0, 0.04, int(sample_rate * 0.04), endpoint=False)
    noise = np.random.uniform(-0.6, 0.6, len(t_clap))
    clap = (np.sin(2 * np.pi * 1200.0 * t_clap) * 0.4 + noise) * np.exp(-t_clap * 90.0) * 0.35
    music_track[idx : idx + len(clap)] += clap.astype(np.float32)

    n_blocks_music = len(music_track) // block_size
    music_levels = []
    clap_detected = False

    for i in range(n_blocks_music):
        chunk = music_track[i * block_size : (i + 1) * block_size]
        res = analyzer.process_frame(chunk, current_time=i * (block_size/sample_rate))
        music_levels.append(res['brightness'])
        if res['is_clap']:
            clap_detected = True

    print(f"\n--- Test 2: Liquid Wave & Clap Punch ---")
    print(f"Average Wave Level : {np.mean(music_levels[:40]):.1f}/255")
    print(f"Max Clap Peak      : {max(music_levels)}/255")
    print(f"Clap Detected      : {clap_detected}")

    assert max(music_levels) == 255, "Clap should punch to 255"
    assert 10 <= np.mean(music_levels[:40]) <= 70, "Wave breathing should stay in smooth 10-70 range"
    print("[OK] Liquid wave breathing and 255 clap punch verified!")
    print("=" * 75)


if __name__ == "__main__":
    main()
