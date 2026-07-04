"""English Listening Learning App - Main Application

A Streamlit-based web application for English intensive listening practice.
Users upload videos, mark cut points, and loop individual clips for
repeated listening.

Features:
- Upload local videos (mp4, mov, avi, mkv)
- Video playback with HTML5 controls
- Mark cut points at the current playback time
- Clip list with click-to-play
- Loop a single clip infinitely
- Previous/Next clip navigation
- Delete clips with automatic renumbering
- Two modes: Full Video / Clip Learning
- Save/Load projects as JSON
- Responsive design for mobile, tablet, and desktop
"""

import os
import json
from pathlib import Path

import streamlit as st

from video_player import video_player
from utils.format import format_time, format_file_size
from utils.video import process_uploaded_video, get_video_url, get_ffmpeg_exe
from utils.project import create_project_json, parse_project_json
from utils.clips import (
    get_clips,
    add_cut_point,
    delete_clip,
    get_clip_label,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SUPPORTED_FORMATS = ["mp4", "mov", "avi", "mkv"]
MAX_VIDEO_SIZE_MB = 100  # Warn for files larger than this
HARD_MAX_SIZE_MB = 200   # Hard limit for base64 encoding

# ---------------------------------------------------------------------------
# Page Configuration
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="英语精听学习",
    page_icon="🎧",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS
# ---------------------------------------------------------------------------

st.markdown(
    """
    <style>
    /* Main container */
    .main .block-container {
        padding-top: 1.5rem;
        padding-bottom: 3rem;
        max-width: 1200px;
    }

    /* Title styling */
    h1 {
        font-weight: 700 !important;
        color: #1a1a2e !important;
    }

    /* Mode selector (radio) */
    .stRadio > div {
        padding-top: 0;
    }

    /* Buttons */
    .stButton > button {
        border-radius: 8px;
        font-weight: 500;
        transition: all 0.2s ease;
        border: 1px solid #e0e0e0;
    }

    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.1);
    }

    /* Active clip button */
    .clip-active button {
        background: linear-gradient(135deg, #4a90d9 0%, #357abd 100%) !important;
        color: white !important;
        border: none !important;
        font-weight: 600 !important;
    }

    /* Clip list items */
    .clip-item-info {
        font-size: 13px;
        color: #888;
        font-variant-numeric: tabular-nums;
    }

    /* Info boxes */
    .stInfo {
        border-radius: 8px;
    }

    /* Sidebar */
    .css-1d391kg {
        padding-top: 1.5rem;
    }

    /* Responsive adjustments */
    @media (max-width: 768px) {
        .main .block-container {
            padding-top: 1rem;
            padding-left: 1rem;
            padding-right: 1rem;
        }
    }

    /* Upload area */
    .stFileUploader > div > div {
        border-radius: 10px;
    }

    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }

    .stTabs [data-baseweb="tab"] {
        padding: 8px 20px;
        border-radius: 8px 8px 0 0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Session State Initialization
# ---------------------------------------------------------------------------

def init_session_state():
    """Initialize all session state variables with default values."""
    defaults = {
        # Video data
        "video_bytes": None,
        "video_name": None,
        "video_mimetype": None,
        "video_url": None,
        "video_size": 0,

        # Clip data
        "cut_points": [],
        "current_clip": None,
        "duration": 0.0,

        # Component communication
        "seek_nonce": 0,

        # Project loading
        "pending_project": None,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


# ---------------------------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------------------------

def handle_video_upload(uploaded_file):
    """Process an uploaded video file and store it in session state.

    Parameters
    ----------
    uploaded_file : UploadedFile
        The uploaded video file from st.file_uploader.
    """
    # Check if this is a new video (different from current)
    if st.session_state.video_name == uploaded_file.name and \
       st.session_state.video_bytes is not None:
        return  # Same video, no action needed

    # Show processing spinner
    file_ext = Path(uploaded_file.name).suffix.lstrip(".").lower()

    with st.spinner("正在处理视频文件..."):
        try:
            video_bytes, video_name, mimetype = process_uploaded_video(uploaded_file)
        except RuntimeError as e:
            st.error(f"视频处理失败: {e}")
            st.info("提示: 请确保已安装 imageio-ffmpeg，或尝试上传 MP4 格式的视频。")
            return
        except Exception as e:
            st.error(f"处理视频时出错: {e}")
            return

    # Check file size
    size_mb = len(video_bytes) / (1024 * 1024)
    if size_mb > HARD_MAX_SIZE_MB:
        st.error(
            f"视频文件过大（{size_mb:.1f}MB）。"
            f"请上传小于 {HARD_MAX_SIZE_MB}MB 的视频文件。"
        )
        return

    if size_mb > MAX_VIDEO_SIZE_MB:
        st.warning(
            f"视频文件较大（{size_mb:.1f}MB），加载可能需要一些时间..."
        )

    # Generate video URL
    with st.spinner("正在加载视频..."):
        video_url = get_video_url(video_bytes, mimetype)

    # If a project was loaded (pending), restore cut points
    if st.session_state.pending_project is not None:
        project = st.session_state.pending_project
        cut_points = project.get("cut_points", [])
        duration = project.get("duration", 0)
        st.session_state.cut_points = cut_points
        st.session_state.duration = duration
        st.session_state.pending_project = None
        st.success(f"项目已恢复！共 {len(cut_points)} 个切点。")
    else:
        st.session_state.cut_points = []
        st.session_state.duration = 0

    # Store in session state
    st.session_state.video_bytes = video_bytes
    st.session_state.video_name = video_name
    st.session_state.video_mimetype = mimetype
    st.session_state.video_url = video_url
    st.session_state.video_size = len(video_bytes)
    st.session_state.current_clip = None
    st.session_state.seek_nonce = 0

    st.rerun()


def handle_project_upload(project_file):
    """Load a project from a JSON file.

    Parameters
    ----------
    project_file : UploadedFile
        The uploaded JSON project file.
    """
    try:
        json_str = project_file.read().decode("utf-8")
        project = parse_project_json(json_str)

        # Store as pending project (will be applied when video is uploaded)
        st.session_state.pending_project = project

        # Clear current video state
        st.session_state.video_bytes = None
        st.session_state.video_name = project["video_name"]
        st.session_state.video_mimetype = project["video_mimetype"]
        st.session_state.video_url = None
        st.session_state.cut_points = project["cut_points"]
        st.session_state.duration = project["duration"]
        st.session_state.current_clip = None
        st.session_state.seek_nonce = 0

        st.success(
            f"项目文件已加载！请重新上传视频文件: "
            f"**{project['video_name']}**"
        )
        st.rerun()

    except ValueError as e:
        st.error(f"项目文件解析失败: {e}")
    except Exception as e:
        st.error(f"加载项目时出错: {e}")


def process_component_result(result):
    """Process the result from the video player component.

    Parameters
    ----------
    result : dict or None
        The component's return value.
    """
    if result is None or not isinstance(result, dict):
        return

    action = result.get("action")

    if action == "cut":
        time = result.get("time", 0)
        if time and time > 0:
            st.session_state.cut_points = add_cut_point(
                st.session_state.cut_points, time
            )

    elif action == "metadata":
        duration = result.get("duration", 0)
        if duration and duration > 0:
            if st.session_state.duration != duration:
                st.session_state.duration = duration


# ---------------------------------------------------------------------------
# Page Renderers
# ---------------------------------------------------------------------------

def render_upload_page():
    """Render the home/upload page when no video is loaded."""
    st.markdown("# 🎧 英语精听学习")
    st.markdown("### 上传视频，开始你的精听之旅")

    st.markdown("---")

    # Check if a project is pending (waiting for video re-upload)
    if st.session_state.pending_project is not None:
        project = st.session_state.pending_project
        st.info(
            f"📁 **项目已加载，等待上传视频**\n\n"
            f"请上传视频文件: **{project['video_name']}**\n\n"
            f"已有切点: {len(project['cut_points'])} 个"
        )
        st.markdown("---")

    # Feature description
    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("#### ✂️ 精准切分")
        st.markdown(
            "播放视频时，在任意位置点击剪切按钮，"
            "快速标记切点，将视频分割为多个片段。"
        )

    with col2:
        st.markdown("#### 🔁 循环播放")
        st.markdown(
            "点击任意片段，自动循环播放该片段，"
            "反复聆听直到完全理解每一个词句。"
        )

    with col3:
        st.markdown("#### 💾 项目保存")
        st.markdown(
            "将切点信息保存为 JSON 文件，"
            "下次打开时恢复学习进度，无需重新切分。"
        )

    st.markdown("---")

    # Instructions
    with st.expander("📖 使用说明", expanded=False):
        st.markdown(
            """
            **快速开始：**

            1. **上传视频** — 在左侧边栏点击「上传视频」按钮，选择本地视频文件
               （支持 MP4、MOV、AVI、MKV 格式）

            2. **添加切点** — 在「完整视频」模式下播放视频，播放到需要切分的位置时
               点击 **✂ 剪切** 按钮，即可在该时间点建立一个切点

            3. **片段学习** — 切换到「片段学习」模式，左侧显示所有片段，
               点击任意片段开始循环播放

            4. **切换片段** — 使用「上一段」「下一段」按钮快速切换片段，
               或点击「停止循环」暂停

            5. **保存项目** — 在左侧边栏点击「保存项目」下载 JSON 文件，
               下次可通过「加载项目」恢复

            **提示：** 建议使用 MP4 格式的视频以获得最佳兼容性。
            其他格式会自动转换为 MP4（需要 FFmpeg）。
            """
        )

    # FFmpeg status
    ffmpeg_exe = get_ffmpeg_exe()
    if ffmpeg_exe:
        st.success("✅ FFmpeg 已就绪 — 支持自动转换 MOV/AVI/MKV 格式")
    else:
        st.warning(
            "⚠️ FFmpeg 未检测到 — 仅支持 MP4 格式。"
            "安装 imageio-ffmpeg 后可自动转换其他格式。"
        )


def render_full_video_mode():
    """Render the Full Video mode — play entire video and add cut points."""
    st.markdown("## 🎬 完整视频模式")
    st.markdown(
        "播放视频，在需要切分的位置点击 **✂ 剪切** 按钮添加切点。"
    )

    st.markdown("---")

    # Video player (full width, with cut button, no looping)
    result = video_player(
        key="player_full",
        video_url=st.session_state.video_url,
        loop_enabled=False,
        show_cut_button=True,
    )

    # Process component result
    process_component_result(result)

    st.markdown("---")

    # Cut points list
    st.markdown("### 📋 切点列表")

    if not st.session_state.cut_points:
        st.info(
            "暂无切点。播放视频并点击 **✂ 剪切** 按钮添加切点。\n\n"
            "添加切点后，视频将被分割为多个片段，"
            "可在「片段学习」模式中循环播放。"
        )
    else:
        # Show cut points in a nice format
        clips = get_clips(
            st.session_state.cut_points,
            st.session_state.duration
        )

        st.markdown(
            f"**共 {len(st.session_state.cut_points)} 个切点，"
            f"{len(clips)} 个片段**"
        )

        st.markdown("")

        # Display cut points
        for i, point in enumerate(st.session_state.cut_points):
            col1, col2, col3 = st.columns([2, 3, 1])

            with col1:
                st.markdown(f"**切点 {i + 1}**")

            with col2:
                st.markdown(f"⏱ {format_time(point)}")

            with col3:
                if st.button("🗑 删除", key=f"del_cut_{i}"):
                    st.session_state.cut_points.pop(i)
                    st.rerun()

        st.markdown("---")

        # Preview clips
        st.markdown("### 📑 片段预览")
        for i, (start, end) in enumerate(clips):
            end_str = format_time(end) if end else "结束"
            st.markdown(
                f"{get_clip_label(i)}: "
                f"`{format_time(start)}` ~ `{end_str}`"
            )

        # Clear all button
        st.markdown("")
        col_clear, col_spacer = st.columns([1, 3])
        with col_clear:
            if st.button("🗑 清除所有切点", type="secondary"):
                st.session_state.cut_points = []
                st.session_state.current_clip = None
                st.rerun()


def render_clip_learning_mode():
    """Render the Clip Learning mode — loop individual clips."""
    st.markdown("## 📚 片段学习模式")

    # Check if there are any cut points
    if not st.session_state.cut_points:
        st.warning(
            "暂无切点！请先在「完整视频」模式下添加切点，"
            "然后切换到「片段学习」模式进行精听练习。"
        )
        return

    clips = get_clips(
        st.session_state.cut_points,
        st.session_state.duration
    )

    st.markdown("---")

    # Two-column layout: clip list (left) + video player (right)
    col_list, col_player = st.columns([1, 2])

    with col_list:
        st.markdown("### 📑 片段列表")
        st.markdown(f"*共 {len(clips)} 个片段*")
        st.markdown("")

        # Clip list
        for i, (start, end) in enumerate(clips):
            end_str = format_time(end) if end else "结束"
            is_active = (st.session_state.current_clip == i)

            # Clip button
            label = get_clip_label(i)
            time_range = f"{format_time(start)} ~ {end_str}"

            # Use a container for styling
            if is_active:
                st.markdown('<div class="clip-active">', unsafe_allow_html=True)

            col_btn, col_del = st.columns([4, 1])

            with col_btn:
                if st.button(
                    f"{label}\n{time_range}",
                    key=f"clip_btn_{i}",
                    use_container_width=True,
                ):
                    st.session_state.current_clip = i
                    st.session_state.seek_nonce += 1
                    st.rerun()

            with col_del:
                if st.button("🗑", key=f"clip_del_{i}", help="删除此片段"):
                    st.session_state.cut_points = delete_clip(
                        st.session_state.cut_points, i
                    )
                    # Adjust current_clip after deletion
                    if st.session_state.current_clip is not None:
                        if i == st.session_state.current_clip:
                            st.session_state.current_clip = None
                        elif i < st.session_state.current_clip:
                            st.session_state.current_clip -= 1
                    st.rerun()

            if is_active:
                st.markdown("</div>", unsafe_allow_html=True)

    with col_player:
        # Determine loop settings based on current clip
        if st.session_state.current_clip is not None and \
           st.session_state.current_clip < len(clips):
            clip = clips[st.session_state.current_clip]
            clip_start, clip_end = clip
            loop_enabled = True
            seek_to = clip_start

            # Handle None end (last clip with unknown duration)
            if clip_end is None:
                loop_end = None  # Will be set to large number in component
            else:
                loop_end = clip_end
        else:
            clip_start = 0
            clip_end = None
            loop_enabled = False
            seek_to = 0
            loop_end = None

        # Video player
        result = video_player(
            key="player_clip",
            video_url=st.session_state.video_url,
            loop_start=clip_start,
            loop_end=loop_end,
            loop_enabled=loop_enabled,
            seek_to=seek_to,
            seek_nonce=st.session_state.seek_nonce,
            auto_play=True,
            show_cut_button=False,
        )

        # Process component result
        process_component_result(result)

        # Current clip info
        if st.session_state.current_clip is not None and \
           st.session_state.current_clip < len(clips):
            clip = clips[st.session_state.current_clip]
            end_str = format_time(clip[1]) if clip[1] else "结束"
            st.markdown("---")
            st.markdown(
                f"### ▶️ 正在播放: {get_clip_label(st.session_state.current_clip)}\n"
                f"**时间范围:** `{format_time(clip[0])}` ~ `{end_str}`  \n"
                f"**进度:** 第 {st.session_state.current_clip + 1} / {len(clips)} 段"
            )
        else:
            st.markdown("---")
            st.info("点击左侧任意片段开始循环播放。")

        # Navigation buttons
        st.markdown("")
        col_prev, col_stop, col_next = st.columns([1, 1, 1])

        with col_prev:
            prev_disabled = (
                st.session_state.current_clip is None or
                st.session_state.current_clip <= 0
            )
            if st.button(
                "⏮ 上一段",
                use_container_width=True,
                disabled=prev_disabled,
            ):
                if st.session_state.current_clip is not None and \
                   st.session_state.current_clip > 0:
                    st.session_state.current_clip -= 1
                    st.session_state.seek_nonce += 1
                    st.rerun()

        with col_stop:
            stop_disabled = st.session_state.current_clip is None
            if st.button(
                "⏹ 停止循环",
                use_container_width=True,
                disabled=stop_disabled,
            ):
                st.session_state.current_clip = None
                st.rerun()

        with col_next:
            next_disabled = (
                st.session_state.current_clip is None or
                st.session_state.current_clip >= len(clips) - 1
            )
            if st.button(
                "⏭ 下一段",
                use_container_width=True,
                disabled=next_disabled,
            ):
                if st.session_state.current_clip is not None and \
                   st.session_state.current_clip < len(clips) - 1:
                    st.session_state.current_clip += 1
                    st.session_state.seek_nonce += 1
                    st.rerun()


def render_sidebar():
    """Render the sidebar with upload, save, and load controls."""
    with st.sidebar:
        st.markdown("# 🎧 英语精听")
        st.markdown("---")

        # --- Upload Section ---
        st.markdown("### 📤 上传视频")

        uploaded_file = st.file_uploader(
            "选择视频文件",
            type=SUPPORTED_FORMATS,
            key="video_uploader",
            help=f"支持 {', '.join(SUPPORTED_FORMATS).upper()} 格式",
        )

        if uploaded_file is not None:
            handle_video_upload(uploaded_file)

        st.markdown("---")

        # --- Project Management ---
        st.markdown("### 💾 项目管理")

        # Save project
        if st.session_state.video_bytes is not None:
            project_json = create_project_json(
                video_name=st.session_state.video_name,
                video_mimetype=st.session_state.video_mimetype,
                cut_points=st.session_state.cut_points,
                duration=st.session_state.duration,
            )

            safe_name = Path(st.session_state.video_name).stem
            st.download_button(
                "💾 保存项目",
                data=project_json.encode("utf-8"),
                file_name=f"{safe_name}_project.json",
                mime="application/json",
                use_container_width=True,
            )
        else:
            st.button(
                "💾 保存项目",
                disabled=True,
                use_container_width=True,
                help="请先上传视频",
            )

        # Load project
        project_file = st.file_uploader(
            "加载项目文件",
            type=["json"],
            key="project_uploader",
            help="加载之前保存的 JSON 项目文件",
        )

        if project_file is not None:
            handle_project_upload(project_file)

        st.markdown("---")

        # --- Video Info ---
        if st.session_state.video_bytes is not None:
            st.markdown("### 📋 视频信息")
            st.markdown(
                f"**文件名:** {st.session_state.video_name}\n\n"
                f"**大小:** {format_file_size(st.session_state.video_size)}\n\n"
                f"**时长:** {format_time(st.session_state.duration)}\n\n"
                f"**切点数:** {len(st.session_state.cut_points)}"
            )

            clips = get_clips(
                st.session_state.cut_points,
                st.session_state.duration
            )
            st.markdown(f"**片段数:** {len(clips)}")

            st.markdown("---")

            # Reset button
            if st.button("🔄 重新开始", use_container_width=True):
                # Clear all state
                for key in list(st.session_state.keys()):
                    if key not in ["video_uploader", "project_uploader"]:
                        del st.session_state[key]
                init_session_state()
                st.rerun()

        st.markdown("---")
        st.caption("🎧 英语精听学习 | Streamlit + HTML5 Video")


# ---------------------------------------------------------------------------
# Main Application
# ---------------------------------------------------------------------------

def main():
    """Main application entry point."""
    init_session_state()
    render_sidebar()

    if st.session_state.video_bytes is None:
        # No video loaded — show upload page
        render_upload_page()
    else:
        # Video loaded — show mode selector and content
        st.markdown("# 🎧 英语精听学习")

        mode = st.radio(
            "学习模式",
            ["完整视频", "片段学习"],
            horizontal=True,
            label_visibility="collapsed",
        )

        st.markdown("---")

        if mode == "完整视频":
            render_full_video_mode()
        else:
            render_clip_learning_mode()


if __name__ == "__main__":
    main()
