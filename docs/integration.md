# Agent integration / 接入说明

从仓库根目录使用 python3 install.py codex、python3 install.py dsh 或 python3 install.py both。默认目标为 ~/.codex/skills 和 ~/.dsh/skills。项目级部署可复制 skills/ai-cross-factory 到项目的 .agents/skills 下，具体以宿主发现规则为准。其他能运行命令的 Agent 可直接使用 acf，不识别 Skill 的工具请手工提供 SKILL.md。

## MCP · stdio

Install the mcp extra with Python 3.10+. Configure your client with the absolute path returned by command -v acf (Windows: where acf). Example client entry:

```json
{
  "mcpServers": {
    "ai-cross-factory": {
      "command": "acf",
      "args": ["mcp"]
    }
  }
}
```

- plan_course(course) → scene IDs, roles, spoken text.
- student_deck(course) → offline HTML string. Treat it as a file.
- compare_courses(before, after) → diff of two manifest objects.

只传入课程或清单对象，不接受文件路径参数。服务无外部上传功能。调用它的模型或客户端仍可能接触输入，请先脱敏。MCP 默认不注册到任何客户端。

## v0.2.0 verification

| Environment | What was checked |
|---|---|
| Codex CLI 0.177.1 | app-server skills/list returned the installed skill enabled |
| DeepSeek Harness 0.2.1-rc.3 | Installed FileSystemSkillProvider discovered the bundle in default roots and loaded the body |
| Python 3.12, macOS, Chrome | Local speech, offline HTML, director markers, two-page PDF, MP4, incremental reuse and review |
| MCP SDK stdio | Tool discovery and student_deck call |

以上测试不代表已向在线模型发送真实任务。Claude Code、WorkBuddy 及其他系统未做宿主兼容认证。运行 python tests/integration.py 可重复集成测试。
