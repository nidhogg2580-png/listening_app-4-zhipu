"""Video processing utilities.

Handles video format conversion (using FFmpeg) and URL generation
for use in the HTML5 video player component.
"""

import os
import base64
import shutil
import tempfile
import subprocess
from pathlib import Path
from typing import Tuple, Optional


def get_ffmpeg_exe() -> Optional[str]:
    """Get the FFmpeg executable path.

    Tries imageio-ffmpeg first (bundled binary), then system FFmpeg.

    Returns
    -------
    str or None
        Path to FFmpeg executable, or None if not found.
    """
    # Try imageio-ffmpeg (bundled, works on Streamlit Cloud)
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        pass
    except Exception:
        pass

    # Try system FFmpeg
    ffmpeg_path = shutil.which("ffmpeg")
    if ffmpeg_path:
        return ffmpeg_path

    return None


def convert_to_mp4(video_bytes: bytes, input_format: str,
                   timeout: int = 300) -> Tuple[bytes, str]:
    """Convert video to H.264 MP4 for browser compatibility.

    Parameters
    ----------
    video_bytes : bytes
        The video file content.
    input_format : str
        The input file extension (e.g., 'mp4', 'mov', 'avi', 'mkv').
    timeout : int
        Maximum conversion time in seconds.

    Returns
    -------
    tuple
        (video_bytes, mimetype) of the converted video.

    Raises
    ------
    RuntimeError
        If conversion fails or FFmpeg is not available.
    """
    input_format = input_format.lower().lstrip(".")

    # MP4 files are already browser-compatible (in most cases)
    if input_format == "mp4":
        return video_bytes, "video/mp4"

    ffmpeg_exe = get_ffmpeg_exe()
    if ffmpeg_exe is None:
        raise RuntimeError(
            "FFmpeg not found. Please install imageio-ffmpeg "
            "(pip install imageio-ffmpeg) or system FFmpeg."
        )

    infile_path = None
    outfile_path = None

    try:
        # Write input to temp file
        with tempfile.NamedTemporaryFile(
            suffix=f".{input_format}", delete=False
        ) as infile:
            infile.write(video_bytes)
            infile_path = infile.name

        outfile_path = infile_path + ".mp4"

        # Run FFmpeg conversion
        result = subprocess.run(
            [
                ffmpeg_exe,
                "-i", infile_path,
                "-c:v", "libx264",
                "-c:a", "aac",
                "-preset", "fast",
                "-movflags", "+faststart",
                "-y",
                outfile_path,
            ],
            capture_output=True,
            timeout=timeout,
        )

        if result.returncode != 0:
            error_msg = result.stderr.decode("utf-8", errors="replace")[-500:]
            raise RuntimeError(f"FFmpeg conversion failed: {error_msg}")

        with open(outfile_path, "rb") as f:
            converted_bytes = f.read()

        return converted_bytes, "video/mp4"

    except subprocess.TimeoutExpired:
        raise RuntimeError(
            f"Video conversion timed out after {timeout} seconds. "
            "Try a shorter video or convert to MP4 manually."
        )
    except Exception as e:
        if isinstance(e, RuntimeError):
            raise
        raise RuntimeError(f"Video conversion failed: {e}")

    finally:
        if infile_path and os.path.exists(infile_path):
            try:
                os.unlink(infile_path)
            except OSError:
                pass
        if outfile_path and os.path.exists(outfile_path):
            try:
                os.unlink(outfile_path)
            except OSError:
                pass


def get_video_data_url(video_bytes: bytes, mimetype: str = "video/mp4") -> str:
    """Convert video bytes to a base64 data URL.

    This works in all environments but can be slow for large files.

    Parameters
    ----------
    video_bytes : bytes
        The video file content.
    mimetype : str
        The MIME type of the video.

    Returns
    -------
    str
        A base64 data URL.
    """
    b64 = base64.b64encode(video_bytes).decode("utf-8")
    return f"data:{mimetype};base64,{b64}"


def get_video_url(video_bytes: bytes, mimetype: str = "video/mp4") -> str:
    """Get a URL for the video bytes.

    Tries Streamlit's internal media file manager for efficiency.
    Falls back to base64 data URL.

    Parameters
    ----------
    video_bytes : bytes
        The video file content.
    mimetype : str
        The MIME type of the video.

    Returns
    -------
    str
        A URL that can be used as the src of a video element.
    """
    # Approach 1: Streamlit's media file manager (efficient, no base64 overhead)
    # This is a private API but works across recent Streamlit versions.
    for import_path in [
        "streamlit.runtime.media_file_manager",
        "streamlit.elements.media",
    ]:
        try:
            module = __import__(import_path, fromlist=["media_file_manager"])
            manager = getattr(module, "media_file_manager")
            url = manager.add(video_bytes, mimetype)
            if url and not url.startswith("data:"):
                return url
        except Exception:
            continue

    # Approach 2: Base64 data URL (always works, but larger)
    return get_video_data_url(video_bytes, mimetype)


def process_uploaded_video(uploaded_file) -> Tuple[bytes, str, str]:
    """Process an uploaded video file.

    Reads the file, converts to MP4 if necessary, and returns the
    video bytes, filename, and mimetype.

    Parameters
    ----------
    uploaded_file : UploadedFile
        Streamlit uploaded file object.

    Returns
    -------
    tuple
        (video_bytes, video_name, mimetype)

    Raises
    ------
    RuntimeError
        If video processing fails.
    """
    video_bytes = uploaded_file.read()
    video_name = uploaded_file.name
    file_ext = Path(video_name).suffix.lstrip(".").lower()

    # Convert to MP4 if not already MP4
    if file_ext != "mp4":
        video_bytes, mimetype = convert_to_mp4(video_bytes, file_ext)
        video_name = Path(video_name).stem + ".mp4"
    else:
        mimetype = "video/mp4"

    return video_bytes, video_name, mimetype
