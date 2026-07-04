"""Clip management utilities.

This module handles the logic for managing cut points and clips.

A "cut point" is a timestamp where the user has marked a boundary.
A "clip" is a segment between two consecutive cut points.

For example, if cut_points = [3, 8, 15] and duration = 20:
    Clip 0: 0 ~ 3
    Clip 1: 3 ~ 8
    Clip 2: 8 ~ 15
    Clip 3: 15 ~ 20

If duration is unknown (0 or None), the last clip's end is None,
meaning it extends to the end of the video.
"""

from typing import List, Optional, Tuple


ClipType = Tuple[float, Optional[float]]


def get_clips(cut_points: List[float], duration: float) -> List[ClipType]:
    """Get list of (start, end) tuples for each clip.

    Parameters
    ----------
    cut_points : list of float
        Sorted list of cut point timestamps.
    duration : float
        Total video duration in seconds. 0 or negative means unknown.

    Returns
    -------
    list of (start, end) tuples
        Each tuple represents a clip. end is None if duration is unknown
        and this is the last clip.
    """
    sorted_points = sorted(cut_points)

    # Remove duplicates (within 0.1 seconds)
    deduped = []
    for p in sorted_points:
        if not deduped or abs(deduped[-1] - p) > 0.1:
            deduped.append(p)
    sorted_points = deduped

    if not sorted_points:
        # No cut points: single clip covering the entire video
        end = duration if duration and duration > 0 else None
        return [(0.0, end)]

    boundaries = [0.0] + sorted_points
    if duration and duration > 0:
        boundaries.append(float(duration))

    clips = []
    for i in range(len(boundaries) - 1):
        clips.append((boundaries[i], boundaries[i + 1]))

    # If duration is unknown, add the last clip (from last cut point to end)
    if (not duration or duration <= 0) and sorted_points:
        clips.append((sorted_points[-1], None))

    return clips


def add_cut_point(cut_points: List[float], time: float) -> List[float]:
    """Add a cut point at the given time.

    Avoids duplicates (within 0.5 seconds of an existing point).
    Returns a new sorted list.

    Parameters
    ----------
    cut_points : list of float
        Existing cut points.
    time : float
        Timestamp to add.

    Returns
    -------
    list of float
        New sorted list of cut points.
    """
    if time is None or time < 0:
        return list(cut_points)

    # Check for duplicates
    for existing in cut_points:
        if abs(existing - time) < 0.5:
            return list(cut_points)

    new_points = sorted(list(cut_points) + [float(time)])
    return new_points


def delete_clip(cut_points: List[float], clip_index: int) -> List[float]:
    """Delete a clip by removing the appropriate cut point.

    The clip is merged with its adjacent clip:
    - For clip 0: removes cut_points[0] (merges with next clip)
    - For clip N (N > 0): removes cut_points[N-1] (merges with previous clip)

    Parameters
    ----------
    cut_points : list of float
        Existing cut points.
    clip_index : int
        0-based index of the clip to delete.

    Returns
    -------
    list of float
        New list of cut points after deletion.
    """
    if not cut_points:
        return list(cut_points)

    if clip_index <= 0:
        # Delete first clip: remove its end boundary
        return list(cut_points[1:])
    else:
        # Delete clip N: remove its start boundary (cut_points[N-1])
        idx = clip_index - 1
        if 0 <= idx < len(cut_points):
            return list(cut_points[:idx] + cut_points[idx + 1:])
        return list(cut_points)


def clear_all_cut_points() -> List[float]:
    """Clear all cut points."""
    return []


def get_clip_label(index: int) -> str:
    """Get a human-readable label for a clip.

    Uses circled numbers for the first 20 clips, then regular numbers.

    Parameters
    ----------
    index : int
        0-based clip index.

    Returns
    -------
    str
        Clip label like '① Clip 1' or 'Clip 21'.
    """
    circled = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
    if index < len(circled):
        return f"{circled[index]} Clip {index + 1}"
    return f"Clip {index + 1}"
