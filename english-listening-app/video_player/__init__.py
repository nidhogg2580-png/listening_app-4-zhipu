"""Custom Streamlit video player component with looping support.

This component wraps an HTML5 video player with JavaScript that handles:
- Video playback with native controls
- Looping a specific time range (for repeated listening)
- Seeking to a specific time
- Reporting current time back to Python (for the "cut" feature)
- Reporting video duration back to Python

The component is declared using Streamlit's `declare_component` API,
which allows bidirectional communication between Python and JavaScript.
"""

import os
import streamlit.components.v1 as components

# Path to the frontend directory containing index.html
_FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "frontend")

# Declare the component
_component_func = components.declare_component(
    "video_player",
    path=_FRONTEND_DIR,
)


def video_player(
    video_url: str = "",
    loop_start: float = 0.0,
    loop_end: float = None,
    loop_enabled: bool = False,
    seek_to: float = 0.0,
    seek_nonce: int = 0,
    auto_play: bool = False,
    show_cut_button: bool = True,
    key: str = None,
):
    """Render a video player component with looping support.

    Parameters
    ----------
    video_url : str
        URL or data URL of the video to play.
    loop_start : float
        Start time of the loop in seconds.
    loop_end : float or None
        End time of the loop in seconds. None means play to the end.
    loop_enabled : bool
        Whether to loop the video between loop_start and loop_end.
    seek_to : float
        Time to seek to (in seconds) when seek_nonce changes.
    seek_nonce : int
        A counter that, when changed, triggers a seek to seek_to.
    auto_play : bool
        Whether to auto-play the video after seeking.
    show_cut_button : bool
        Whether to show the "Cut" button below the video.
    key : str
        Streamlit component key.

    Returns
    -------
    dict or None
        Data sent from the component. Possible actions:
        - {"action": "cut", "time": 12.34} — user clicked the cut button
        - {"action": "metadata", "duration": 120.5} — video metadata loaded
        Returns None on the first render.
    """
    # Handle None loop_end (play to end of video)
    if loop_end is None:
        loop_end = 999999.0  # Large number; effectively no loop end

    component_value = _component_func(
        key=key,
        video_url=video_url,
        loop_start=float(loop_start),
        loop_end=float(loop_end),
        loop_enabled=loop_enabled,
        seek_to=float(seek_to),
        seek_nonce=int(seek_nonce),
        auto_play=auto_play,
        show_cut_button=show_cut_button,
    )

    return component_value
