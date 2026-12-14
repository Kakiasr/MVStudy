# 19 — 学生查看自己各版成绩

**Parent:** [9 号 Spec](../../../docs/task-09-spec.md) · [共享契约与关闭规则](../../../docs/development.md)

**What to build:** 从学⑤～⑦查看待交任务、最新进度及历次提交，用 T4 读取所选版本的成绩。

**Blocked by:** [18 — 批改教师实际选定的提交](18-grade.md)

**Status:** done

- [x] 先批 v1 再交 v2：列表显示 v2 待批，历史 v1 仍显示原分和评语。
- [x] 更换学生账号，无法通过链接访问原作业的附件、评语或成绩。

**联调证据（d6208fa、503b2ee）** 已使用正式 T2/T4 路由。Playwright 重交 ZIP 后重新登录，列表显示第 2 版待批，历史第 1 版仍显示 0 分和原评语。数据库测试另验证教师写入 0 分后双方回读、旧版评分 409、其他学生读取附件或成绩 404、退班后不可读。

2026-12-14 按[联调说明](../../../backend/mvstudy/domains/submissions/README.md)配置 PostgreSQL 16，设置独立 TEST_DATABASE_URL 和 TASK09_TEST_DATABASE_URL。运行 `PYTHONPATH=backend python -m pytest backend/mvstudy/domains tests -q -rs`，338 passed。`npm run build --prefix frontend`、`python tools/check_layout.py` 均通过。

**集成分支验收（2026-12-14）** 143452e 合入任务四 PR #30 的 1db00b8 与 ff54b0f，前置票 18 在本分支已完成。0ac48cc 通过正式发布、提交、批改 0 分、重交、拒绝旧版改分和同班账号隔离的连续测试。Playwright 复验列表第 2 版待批，第 1 版保留 0 分与原评语。

使用独立 PostgreSQL 16 测试库设置 TEST_DATABASE_URL 和 TASK09_TEST_DATABASE_URL，执行 `PYTHONPATH=backend python -m pytest backend/mvstudy/domains tests -q -rs`，346 passed。另通过 `npm run build --prefix frontend` 与 `python tools/check_layout.py`。本记录随 PR #31 合入主线。
