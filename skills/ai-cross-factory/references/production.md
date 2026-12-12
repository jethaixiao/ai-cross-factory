# 拍摄与交付备忘

## 起稿
使用 scripts/demo.json 的 UTF-8 结构。title 是项目标题，scenes 依次排列。title 和 body 必填，reading 放离线精读，voice 写实际朗读稿。action 写素材名、点击位置与预期状态。prompt 仅放需要粘贴的文字。多次操作拆成多页。quiz 中 answer 从 0 开始，why 写判断理由。保留用户事实，不在阅读材料中虚构来源。

## 拍摄
先展示可验证结果。新建演示账户或空白工作区，隐藏消息、历史与头像。录 10 秒并重新打开文件检查清晰度。操作顺序为入口、输入、状态变化、结果。先剪掉等待，再对齐声音。没有界面访问时交付录屏脚本，标注待补录项。使用即梦等服务时按已授权范围工作，未经授权不发送素材。屏幕名和语音稿分开维护，例如屏幕保留 ima，朗读用“艾玛”。

## 命令
从 Skill 目录运行。输出目录必须是新路径。build 需要 Python 3.9+。render 还需 Playwright 和 Chromium，可加 --chrome 使用已安装的 Chrome。媒体合成及 check 需要含 libx264 的 FFmpeg。

    python3 scripts/factory.py build course.json draft
    python3 scripts/factory.py render course.json proof
    python3 scripts/factory.py check proof/lesson.mp4 review

只渲染受信任的本地素材。先确认 audio 和 clip 指向本次授权的项目文件。每页 audio 指向一段独立音频，路径相对 JSON。缺省全课音频时仅出图文。clip 可选，用真实录屏覆盖该页视频轨，静音处理。页面按 30 fps 取整，旁白前留 9 帧、后留 15 帧。长视频截短，短视频末帧停留，所以要在合成前检查最后一个动作的时间。timeline.csv 的 stop_exclusive 不包含该帧。文字溢出请拆页。

## 验收
review.log 的 freeze_start 表示近静止超过 4 秒，silence_start 表示低于 -42 dB 超过 1.5 秒，scd 为画面突变候选。阈值用于定位，静态阅读、黑场和正常切换都可能命中。检查前后各五秒。确认文件可播放、专名读音正确、文字无截断、画面对应动作。将文件版本、时间码、异常、改法和复验结果写入交接记录。禁止直接发布整个输出目录。
