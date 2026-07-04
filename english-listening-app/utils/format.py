"""Time formatting utilities."""

import math


def format_time(seconds):
    """Format seconds as MM:SS or H:MM:SS.

    Parameters
    ----------
    seconds : float or int or None
        Time in seconds.

    Returns
    -------
    str
        Formatted time string.
    """
    if seconds is None:
        return "00:00"

    try:
        seconds = float(seconds)
    except (TypeError, ValueError):
        return "00:00"

    if math.isnan(seconds) or math.isinf(seconds) or seconds < 0:
        return "00:00"

    total_seconds = int(seconds)
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    secs = total_seconds % 60

    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def format_time_with_ms(seconds):
    """Format seconds as MM:SS.mmm (with milliseconds).

    Parameters
    ----------
    seconds : float or int or None
        Time in seconds.

    Returns
    -------
    str
        Formatted time string with milliseconds.
    """
    if seconds is None:
        return "00:00.000"

    try:
        seconds = float(seconds)
    except (TypeError, ValueError):
        return "00:00.000"

    if math.isnan(seconds) or math.isinf(seconds) or seconds < 0:
        return "00:00.000"

    ms = int((seconds % 1) * 1000)
    total_seconds = int(seconds)
    minutes = (total_seconds % 3600) // 60
    secs = total_seconds % 60
    hours = total_seconds // 3600

    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}.{ms:03d}"
    return f"{minutes:02d}:{secs:02d}.{ms:03d}"


def format_duration(seconds):
    """Format duration in a human-readable way (alias for format_time)."""
    return format_time(seconds)


def format_file_size(size_bytes):
    """Format file size in bytes to a human-readable string.

    Parameters
    ----------
    size_bytes : int
        Size in bytes.

    Returns
    -------
    str
        Formatted size string (e.g., '12.5 MB').
    """
    if size_bytes is None or size_bytes < 0:
        return "0 B"

    size = float(size_bytes)
    for unit in ["B", "KB", "MB", "GB"]:
        if size < 1024.0:
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} TB"
