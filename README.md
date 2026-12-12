# AI Cross Factory

把一份课程数据做成学生课件、讲师提词页、练习和配音视频。A local-first Codex skill for producing screen-recorded lessons.

[Skill 入口](skills/ai-cross-factory/SKILL.md) · [样例课程](skills/ai-cross-factory/scripts/demo.json) · [拍摄与交付手册](skills/ai-cross-factory/references/production.md)

## 安装到 Codex

在 macOS 或 Linux 终端执行。若同名 Skill 已安装，请先检查本地改动。重新打开 Codex 后调用。

```sh
git clone https://github.com/jethaixiao/ai-cross-factory.git
cd ai-cross-factory
dest="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$dest"
test ! -e "$dest/ai-cross-factory" && cp -R skills/ai-cross-factory "$dest/"
```

> 使用 $ai-cross-factory 将两次签到记录做成一节三分钟微课。给学生看统计结果，给讲师看操作步骤和提示词。用虚构编号，附一道练习。

## 直接试跑

Python 3.9+ 即可生成离线网页，不需要 API 密钥。每次使用新的输出目录。

```sh
cd skills/ai-cross-factory
python3 scripts/factory.py build scripts/demo.json draft
```

打开 draft/student.html。左右键翻页。coach.html 另含黑底动作页和提示词复制按钮。quiz.html 为练习，answers.txt 与 voice.txt 仅供制作。修改 JSON 可重建。

## 高清封面、讲义和视频

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install playwright
python -m playwright install chromium
python scripts/factory.py render scripts/demo.json print-demo
```

每页一张 1920×1080 PNG，可用首图做封面。handout.pdf 为学生讲义。建议安装中文字体。已有 Google Chrome 可跳过 Chromium 下载，在 render 末尾加 --chrome。

复制样例到 course.json，给每个场景添加 audio 字段，例如 "audio": "01.wav"。如有提前剪好的实操，可加 "clip": "01.mp4"。安装带 libx264 的 FFmpeg 后执行以下命令。

```sh
python scripts/factory.py render course.json video
python scripts/factory.py check video/lesson.mp4 review
```

成片跟随音频时长。录屏的原音会被舍弃，画面按页截断或停留。检查 timeline.csv 和 review/review.log，再人工验收。脚本不代登录、录制屏幕、合成语音或自动遮盖隐私。只使用可信文件和已获授权的音视频。勿公开原始素材或教师答案。

## 开发

仓库根目录运行 python3 -m unittest discover -s tests 。MIT 许可证适用于本仓库原创内容。外部程序和自备素材遵循各自的许可。
