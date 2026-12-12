# AI Cross Factory

[English](README.en.md) · [下载 Skill](https://github.com/jethaixiao/ai-cross-factory/releases/latest) · [21 秒演示](https://github.com/jethaixiao/ai-cross-factory/releases/download/v0.2.0/director.mp4) · [课程 JSON](skills/ai-cross-factory/scripts/demo.json)

把同一份课程稿用在三个地方。学生看白底课件，讲师跟黑底操作页录屏，剪辑师按场景编号替换镜头并审片。支持 Codex、DeepSeek Harness、独立命令行和 MCP。所有自带示例均为虚构数据。

![示例课件、提词页、测验与审片记录](docs/preview.png)

## 选一种开始

**只装 Skill**　下载 Release 的 ai-cross-factory.zip，解压后将 ai-cross-factory 文件夹放进 ~/.codex/skills/ 或 ~/.dsh/skills/，重新打开会话。也可以用 Python 3.9+ 从源码安装。

```sh
git clone https://github.com/jethaixiao/ai-cross-factory.git
cd ai-cross-factory
python3 install.py both
```

可把 both 换成 codex、dsh 或 agents。已有版本加 --upgrade，旧目录会备份到对应配置根目录下的 acf-backups。模型调用示例：

> 使用 ai-cross-factory，用 A、B、A 三行签到记录做一节小课。让学生理解人次与人数，给老师准备黑底操作页和可复制提示词。交接时列出还有哪些素材要补。

**直接运行**　从仓库根目录执行以下命令。基础 HTML 不需要模型、API Key 或第三方包。

```sh
python3 skills/ai-cross-factory/scripts/factory.py build skills/ai-cross-factory/scripts/demo.json draft
```

打开 draft/coach.html，左右键翻页。录制开始时点“开始 / 标记”，出错点“重录”，结束前点“导出”。计时从第一次按键开始，刷新会丢失。请用单独的录屏工具采集目标窗口。学生只看 student.html 和 quiz.html。

## 完整环境

以下示例用 macOS 或 Linux 终端，建议 Python 3.12。视频另需装有 libx264 的 FFmpeg 和 ffprobe。需要中文字体。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install '.[render,mcp]'
python -m playwright install chromium
acf init demo
acf plan demo/course.json plan
acf record demo/course.json rehearsal
acf render demo/course.json proof
acf export proof delivery
```

已有 Chrome 可跳过浏览器下载，并为 render 加 --chrome。每次指定不存在的新输出目录。record 和 slides 是 build 的别名。没有音频时 render 生成 PDF 和逐页 PNG。export 按学生文件白名单打包，教师答案和标记不入包。发放前仍需人工检查。

**快速试听**　以下仅限 macOS，先检查 say -v '?' 中有示例指定的 Tingting 或修改 voices。

```sh
acf voice demo/course.json speech --say
acf render speech/course.json video
acf inspect video/lesson.mp4 audit --cues video/cues.json
```

其他语音工具使用 acf voice demo/course.json jobs 输出角色和发音任务。给每页填入相对路径 audio，实操另填 clip。视频按音频长度截尾或停帧，丢弃原声。时间轴、场景字幕与审片报告用于复核。只处理可信本地媒体。不要把有隐私内容的录屏或报告公开。

**局部更新**　保留场景 id，改完原稿后执行以下命令。

```sh
acf diff speech/course.json delta --before video/manifest.json
acf render speech/course.json revised --reuse video
```

先读 delta/changes.json。若有 review_stale_audio 请核对旧音频。第二条命令复用已验证且画面和时长不变的无声视频段，重新封装全片。音频变化可能改变其后所有时间码。

## 集成与边界

- [录屏导演](skills/ai-cross-factory/references/director.md) · [配音和审片](skills/ai-cross-factory/references/production.md) · [跨工具交接](skills/ai-cross-factory/references/handoff.md) · [JSON Schema](skills/ai-cross-factory/scripts/course.schema.json)
- [MCP 客户端配置与兼容性](docs/integration.md)。服务通过 stdio 接收课程对象，支持计划、学生 HTML 和版本对比。不需要启用 MCP 就能使用 Skill。
- 可选 --ocr chi_sim+eng 需要 Tesseract 和语言包。每 5 秒抽查有限的敏感文字模式。审片报告只定位候选问题，无法自动确认语义一致、隐私清除或按钮操作成功。
- 三种配色 paper、jade、night。没有直接登录外部平台、无人值守操作软件或复刻任意 PPT 模板的功能。
- 基础测试 python3 -m unittest discover -s tests 。完整环境运行 python tests/integration.py ，使用 Chrome 时加环境变量 ACF_CHROME=1。

[MIT](LICENSE) · 自备素材与外部依赖适用各自许可。
