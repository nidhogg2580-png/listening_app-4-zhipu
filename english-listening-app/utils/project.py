"""Project save/load utilities.

Handles serialization and deserialization of project state to/from JSON.
"""

import json
from pathlib import Path
from typing import Dict, Any, Optional


def create_project_json(
    video_name: str,
    video_mimetype: str,
    cut_points: list,
    duration: float,
) -> str:
    """Create a project JSON string.

    Parameters
    ----------
    video_name : str
        Name of the video file.
    video_mimetype : str
        MIME type of the video.
    cut_points : list of float
        List of cut point timestamps.
    duration : float
        Total video duration in seconds.

    Returns
    -------
    str
        JSON string of the project data.
    """
    project = {
        "version": "1.0",
        "video_name": video_name,
        "video_mimetype": video_mimetype,
        "duration": float(duration),
        "cut_points": [float(p) for p in cut_points],
    }
    return json.dumps(project, ensure_ascii=False, indent=2)


def parse_project_json(json_str: str) -> Dict[str, Any]:
    """Parse a project JSON string.

    Parameters
    ----------
    json_str : str
        JSON string of project data.

    Returns
    -------
    dict
        Parsed project data with keys:
        - video_name (str)
        - video_mimetype (str)
        - duration (float)
        - cut_points (list of float)

    Raises
    ------
    ValueError
        If the JSON is invalid or missing required fields.
    """
    try:
        project = json.loads(json_str)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON: {e}")

    required_fields = ["cut_points"]
    for field in required_fields:
        if field not in project:
            raise ValueError(f"Missing required field: {field}")

    return {
        "video_name": project.get("video_name", "unknown.mp4"),
        "video_mimetype": project.get("video_mimetype", "video/mp4"),
        "duration": float(project.get("duration", 0)),
        "cut_points": [float(p) for p in project.get("cut_points", [])],
    }


def save_video_to_disk(
    video_bytes: bytes, video_name: str, data_dir: str = "data"
) -> str:
    """Save video to disk for local development.

    Parameters
    ----------
    video_bytes : bytes
        Video file content.
    video_name : str
        Video filename.
    data_dir : str
        Directory to save the video.

    Returns
    -------
    str
        Path to the saved video file.
    """
    data_path = Path(data_dir)
    data_path.mkdir(exist_ok=True)
    video_path = data_path / video_name
    with open(video_path, "wb") as f:
        f.write(video_bytes)
    return str(video_path)


def load_video_from_disk(video_path: str) -> Optional[bytes]:
    """Load video from disk.

    Parameters
    ----------
    video_path : str
        Path to the video file.

    Returns
    -------
    bytes or None
        Video file content, or None if the file doesn't exist.
    """
    path = Path(video_path)
    if path.exists():
        with open(path, "rb") as f:
            return f.read()
    return None
