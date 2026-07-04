# 🎧 英语精听学习应用

一个基于 Python + Streamlit 的英语精听（Repeated Listening）学习网站。上传视频，标记切点，循环播放片段，反复精听。

## ✨ 功能特性

| 功能 | 说明 |
|------|------|
| 📤 视频上传 | 支持 mp4 / mov / avi / mkv 格式，自动转换为浏览器兼容的 MP4 |
| ▶️ 视频播放 | HTML5 原生播放器，支持播放/暂停/拖动进度条 |
| ✂️ 视频切割 | 播放到任意位置点击「剪切」即可建立切点，无需真正裁剪视频 |
| 📋 片段列表 | 左侧显示所有片段，点击即可跳转播放 |
| 🔁 重复播放 | 选中片段后自动无限循环，直到切换或停止 |
| ⏮⏭ 上下切换 | 一键切换到上一段/下一段，自动开始循环播放 |
| 🗑 删除片段 | 删除任意片段，自动重新编号 |
| 📑 双模式 | 「完整视频」模式正常播放，「片段学习」模式专注精听 |
| 💾 项目保存 | 保存切点和片段信息为 JSON，下次加载恢复 |
| 📱 响应式布局 | 适配手机、iPad、平板、桌面 |

## 🛠 技术栈

- **Python 3.9+**
- **Streamlit** — Web 框架
- **HTML5 Video** — 视频播放
- **FFmpeg** (via `imageio-ffmpeg`) — 视频格式转换
- **Streamlit Custom Component** — 自定义视频播放器组件（支持循环播放和时间通信）

## 📦 项目结构

```
english-listening-app/
├── app.py                          # 主应用
├── requirements.txt                # Python 依赖
├── README.md                       # 项目文档
├── .streamlit/
│   └── config.toml                 # Streamlit 配置
├── .gitignore
├── video_player/                   # 自定义视频播放器组件
│   ├── __init__.py                 # 组件 Python 声明
│   └── frontend/
│       └── index.html              # 组件前端（HTML + CSS + JS）
├── utils/                          # 工具模块
│   ├── __init__.py
│   ├── format.py                   # 时间格式化
│   ├── clips.py                    # 片段管理逻辑
│   ├── video.py                    # 视频处理（FFmpeg 转换）
│   └── project.py                  # 项目保存/加载
└── data/                           # 运行时数据目录
    └── .gitkeep
```

## 🚀 本地运行

### 1. 克隆项目

```bash
git clone https://github.com/your-username/english-listening-app.git
cd english-listening-app
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 启动应用

```bash
streamlit run app.py
```

浏览器会自动打开 `http://localhost:8501`。

## ☁️ 部署到 Streamlit Community Cloud

### 1. 上传到 GitHub

将项目推送到 GitHub 仓库：

```bash
git add .
git commit -m "Initial commit"
git push origin main
```

### 2. 部署到 Streamlit Cloud

1. 访问 [share.streamlit.io](https://share.streamlit.io/)
2. 点击 **New app**
3. 选择你的 GitHub 仓库
4. 设置：
   - **Repository:** `your-username/english-listening-app`
   - **Branch:** `main`
   - **Main file path:** `app.py`
5. 点击 **Deploy**

部署完成后，即可获得一个公开的在线应用链接。

## 📖 使用指南

### 基本流程

1. **上传视频**：在左侧边栏点击「上传视频」，选择本地视频文件
2. **添加切点**：在「完整视频」模式下播放视频，到达需要切分的位置时点击 **✂ 剪切**
3. **学习片段**：切换到「片段学习」模式，点击左侧片段列表中的任意片段
4. **循环精听**：选中的片段会自动无限循环播放
5. **切换片段**：使用「上一段」「下一段」按钮快速切换
6. **保存进度**：点击「💾 保存项目」下载 JSON 文件，下次加载恢复

### 快捷操作

| 操作 | 说明 |
|------|------|
| 点击片段 | 跳转到该片段并开始循环播放 |
| 上一段 / 下一段 | 切换到相邻片段，自动开始循环 |
| 停止循环 | 停止当前片段的循环，视频继续播放 |
| 🗑 删除 | 删除片段（与上一片段合并），自动重新编号 |

## ⚠️ 注意事项

- **视频大小**：建议使用 100MB 以下的视频文件。过大的文件可能加载缓慢。
- **格式转换**：非 MP4 格式（mov/avi/mkv）会自动通过 FFmpeg 转换为 H.264 MP4，转换可能需要一些时间。
- **浏览器兼容**：推荐使用 Chrome / Edge / Safari 最新版本。
- **项目文件**：保存的 JSON 文件仅包含切点信息，不包含视频文件本身。加载项目后需要重新上传视频。
- **Streamlit Cloud**：免费版资源有限，建议使用较短的视频片段。

## 🔧 技术说明

### 视频播放器组件

项目使用 Streamlit 的 `declare_component` API 创建了一个自定义视频播放器组件（`video_player/`），实现了以下功能：

- **Python → JavaScript**：传递视频 URL、循环起止时间、跳转指令
- **JavaScript → Python**：回传剪切时间点、视频时长
- **循环播放**：通过 `timeupdate` 事件监听，到达片段结尾时自动跳回开头

### 视频格式转换

使用 `imageio-ffmpeg` 包内置的 FFmpeg 二进制文件，无需系统安装 FFmpeg，可直接在 Streamlit Cloud 上运行。

### 数据存储

- 切点信息存储在 Streamlit 的 `session_state` 中
- 保存项目时导出为 JSON 文件
- 不对视频文件进行任何修改，仅记录时间标记

## 📝 License

MIT License
