"""Verbindliche PMR446-Kanaltabelle (analog, 12,5-kHz-Raster)."""

from __future__ import annotations

# Kanalnummer -> Mittenfrequenz in Hz
CHANNELS: dict[int, int] = {
    1: 446_006_250,
    2: 446_018_750,
    3: 446_031_250,
    4: 446_043_750,
    5: 446_056_250,
    6: 446_068_750,
    7: 446_081_250,
    8: 446_093_750,
    9: 446_106_250,
    10: 446_118_750,
    11: 446_131_250,
    12: 446_143_750,
    13: 446_156_250,
    14: 446_168_750,
    15: 446_181_250,
    16: 446_193_750,
}


def frequency_hz(channel: int) -> int:
    """Mittenfrequenz eines Kanals in Hz."""
    return CHANNELS[channel]


def frequency_mhz(channel: int) -> float:
    """Mittenfrequenz eines Kanals in MHz (z. B. 446.00625)."""
    return CHANNELS[channel] / 1_000_000.0
