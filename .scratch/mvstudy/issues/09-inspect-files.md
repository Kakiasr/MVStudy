# 09 — 在提交前查看可评审源码清单

**Parent:** [9 号 Spec](../../../docs/task-09-spec.md) · [共享契约与关闭规则](../../../docs/development.md)

**What to build:** 学生选择源码、压缩包或结果图，看到待提交文件名和可评审的 UTF-8 成员；用固定版本样例打通选择与失败反馈。

**Blocked by:** None — can start immediately

**Status:** done

- [ ] 原包与包内 main.py 可区分；同名不同目录成员有独立身份，重选不污染上一版。
- [ ] 超限、越界路径、链接、重复成员均按文件策略处理；可读限制含展开字节数和成员数。

**已合入主线，实施提交 93dd9ff（PR #24）：** 学生首页 → 作业附件预检。登录后可选择多个文件，页面逐个调用 `POST /api/submissions/inspect-files`。固定样例包含 `main.py` 与 `src/main.py`，包内用完整路径区分，重新选择会替换清单。ZIP 支持普通存储与 Deflate。单附件上限 10 MiB，ZIP 最多 200 个成员、展开最多 50 MiB，单个可评审文本最多 512 KiB。

- `PYTHONPATH=backend python -m pytest backend/mvstudy/domains/submissions -q`：10 passed，覆盖越界、链接、重复成员、损坏 ZIP、展开与成员数上限、权限和非 UTF-8 文件。
- `npm run build --prefix frontend`：通过。用 PostgreSQL 16 开发库登录学生账号，在浏览器验证同名源码路径、越界包错误，以及重选后的清单。
- `python tools/check_layout.py`：在集成提交 503b2ee 上通过。

正式提交已在 d6208fa 复用预检规则。2026-12-14 在 PostgreSQL 16 上用 Playwright 复验，原包、main.py 与 src/main.py 可区分。
