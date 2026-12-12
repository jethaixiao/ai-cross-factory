# 跨 Agent 续做

交接需指明当前课程 JSON、发布候选目录、未决问题、已授权素材和下一步。保留已用场景 id，调整顺序不重编号。源稿和输出分开，旧工程没有 id 时先按原顺序固定 s001 等编号。

    acf diff course.json delta --before proof/manifest.json
    acf render course.json revised --reuse proof
    acf inspect revised/lesson.mp4 qa --cues revised/cues.json
    acf export revised delivery

检查 delta/changes.json。review_stale_audio 表示口播变化但音频哈希未变化，先核对或重录。新增、删除或调序后不要沿用旧时间码。复用仅针对同图或同视频、同帧长且旧文件校验通过的无声片段。每次重新生成页面、音轨与封装。旧缓存仅从受信任的工程读取。

学生包仅收 student.html、quiz.html、handout.pdf、000.png、lesson.mp4、lesson.srt 中已生成的文件。白名单不能发现学生正文或镜头里的敏感信息。
