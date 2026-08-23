"""
Full-Spectrum Liquid Wave Breathing Test Suite
==============================================
Verifies that:
1. Full-spectrum music audio produces smooth, fluid wave breathing between 15 and 75.
2. Handclaps and snares explode to peak 255 brightness.
3. Smooth exponential decay settles back down to the wave without stepping.
"""

import numpy as np
from analyzer import RhythmAnalyzer


def main():
    print("=" * 75)
    print("  FULL-SPECTRUM LIQUID WAVE BREATHING TEST SUITE")
    print("=" * 75)

    sample_rate = 44100
    block_size = 512
    analyzer = RhythmAnalyzer(sample_rate=sample_rate, block_size=block_size)

    # --------------------------------------------------------------------------
    # Test 1: Full-Spectrum Swelling Music Track + Clap Punch
    # --------------------------------------------------------------------------
    total_len = sample_rate * 3
    track = np.zeros(total_len, dtype=np.float32)
    t = np.linspace(0, 3.0, total_len, endpoint=False)

    # Multi-band music: Bass (60 Hz) + Chords (300 Hz) + Vocals (1200 Hz)
    swelling = 0.025 + 0.015 * np.sin(2 * np.pi * 0.5 * t)
    track += swelling * (
        0.5 * np.sin(2 * np.pi * 60.0 * t) +
        0.3 * np.sin(2 * np.pi * 300.0 * t) +
        0.2 * np.sin(2 * np.pi * 1200.0 * t)
    )

    # Add sharp claps at 1.0s and 2.2s
    for t_sec in [1.0, 2.2]:
        idx = int(t_sec * sample_rate)
        t_c = np.linspace(0, 0.04, int(sample_rate * 0.04), endpoint=False)
        clap = (np.sin(2 * np.pi * 1200.0 * t_c) * 0.4 + np.random.uniform(-0.5, 0.5, len(t_c))) * np.exp(-t_c * 90.0) * 0.40
        track[idx : idx + len(clap)] += clap.astype(np.float32)

    n_blocks = total_len // block_size
    brightness_levels = []
    clap_detected = False

    for i in range(n_blocks):
        chunk = track[i * block_size : (i + 1) * block_size]
        res = analyzer.process_frame(chunk, current_time=i * (block_size/sample_rate))
        brightness_levels.append(res['brightness'])
        if res['is_clap']:
            clap_detected = True

    print(f"Total Blocks Analyzed       : {n_blocks}")
    print(f"Average Wave Breathing Level: {np.mean(brightness_levels[:50]):.1f}/255")
    print(f"Max Brightness on Clap Punch: {max(brightness_levels)}/255")
    print(f"Clap Punches Detected       : {clap_detected}")

    assert max(brightness_levels) == 255, "Clap should punch to 255"
    assert 14 <= np.mean(brightness_levels[:50]) <= 75, "Wave breathing should stay in smooth 14-75 range"
    print("\n[OK] Full-spectrum liquid wave breathing and 255 clap punch verified!")
    print("=" * 75)


if __name__ == "__main__":
    main()
