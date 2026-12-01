# vibe-concept-video

输入一个概念，制作约 2–3 分钟、16:9、无旁白的中文知识动画短片。包含讲解设计、原创 Canvas 动画、连续配乐、MP4 导出和验收工具。

## 安装

将本仓库目录放入 `~/.codex/skills/vibe-concept-video`。在 Codex 中调用 `$vibe-concept-video 幸存者效应`，或阅读 [SKILL.md](SKILL.md)。

## 环境与配乐

需要 Python 3.10+、Pillow、Playwright、Chrome，以及 ffmpeg/ffprobe。先在可信环境中安装所需依赖，再编辑 `references/local-profile.json`，指定本机工具和有权使用的配乐路径。配乐必须长于成片；仓库不包含音乐。

```powershell
python scripts/film_tool.py doctor
python scripts/film_tool.py init <工程目录> --plan <时间轴.json> --music <配乐文件>
```

初始化生成工程骨架；仍需按分镜编写原创 `scenes.js`，不能直接将空骨架当成视频。详见 [制作流程](references/production.md) 与 [创作方向](references/creative-direction.md)。

## 文件

- `SKILL.md`：技能入口与工作流程。
- `scripts/film_tool.py`：初始化、画面复查、分段渲染、配乐与验收。
- `assets/canvas/`：基础绘图工具；每条视频的场景另行创作。
- `assets/fonts/`：Noto Sans SC 及其 SIL Open Font License。

上传副本不包含个人绝对路径、本地音频、视频成品或 Python 缓存。字体许可见 `assets/fonts/OFL-NotoSansSC.txt`；本仓库没有擅自为用户创作代码声明开源许可。
