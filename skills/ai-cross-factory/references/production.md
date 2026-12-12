# 制作与审片

命令中的 acf 也可以换成 python3 /path/to/scripts/factory.py。每次使用新输出目录。JSON 使用 UTF-8，结构见 scripts/course.schema.json。基础 HTML 使用 Python 3.9+，render 另需 Playwright 和 Chromium，使用本机 Chrome 可加 --chrome。视频还需 FFmpeg、ffprobe、libx264。仅使用可信本地媒体，路径相对 JSON，不可越出项目。

## 画面与声音
- acf build course.json draft 输出离线课件、录屏引导、朗读稿、清单。有 quiz 时同时出单选题和独立答案。answer 从 0 开始。theme 可选 paper、night、jade。把精读放入 reading。每页字太多时拆页。
- acf voice course.json jobs 生成 jobs.json。lexicon 只影响口播，按最长字面词优先替换，大小写敏感。用 role 区分讲师、访谈对象。用已获授权的 TTS 或录音生成单独音频，将每页 audio 写入课程 JSON。macOS 的 --say 可用 voices 角色表和已安装声音生成 AIFF 与配套 JSON，不接收带 clip 的项目。需要实录时再把镜头放入新 JSON 同级目录并补路径。外部服务不会自动调用。
- acf render course.json proof 出逐页 PNG 和 PDF。完整提供每页音频时还输出 lesson.mp4、场景级 SRT、timeline.csv 与 cues.json。字幕来自 caption 或原朗读稿，不是转写。30 fps，旁白前 9 帧、后 15 帧，stop_exclusive 不含该帧。可选 clip 替换画面，原声舍弃，超长截断，过短末帧停留。逐项核对 clip_status，尤其 cut。静态页保持固定位置。

## 检查
acf inspect proof/lesson.mp4 audit --cues proof/cues.json 。打开 review.html 对照期望画面、台词和截图。at 只用于检查，软件不猜测按钮是否点击成功。初检找低于 -42 dB 达 1.5 秒、近静止达 4 秒及突变间距小于 0.25 秒的候选。截图最多 48 张，其余读 events.json。可选 --ocr chi_sim+eng 需要 Tesseract 和对应语言包，每 5 秒扫描部分邮箱、号码、路径和机器人字样。抽样会漏检。逐段复核姓名、账号及字幕，前后各五秒连看。报告、截图和日志仅供内部。
