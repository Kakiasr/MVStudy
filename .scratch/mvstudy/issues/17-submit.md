# 17 — 上传并重交不可变的作业版本

**Parent:** [9 号 Spec](../../../docs/task-09-spec.md) · [共享契约与关闭规则](../../../docs/development.md)

**What to build:** 接入 T2/F1/S1～S3/E1；名单内学生提交，教师可按确切版本取得附件列表和有限源码。

**Blocked by:** [09 — 在提交前查看可评审源码清单](09-inspect-files.md)；[16 — 发布面向固定名单的教学任务](16-assign.md)

**Status:** done

- [x] 同一学生交两次得到不同编号和递增版本；并发重交不产生重复 revision，历史源码仍可读取。
- [x] 截止后返回 409；上传失败无成功提交事件；混配 submission_id/file_id 或访问他人文件得 404。
- [x] 独立 .py 与合法包内成员都可经 S3 读取；原包可按权限下载。

**联调证据（d6208fa、503b2ee）** 迁移 0006 已建立固定名单复合外键。通过正式 T1 发布任务并经 S1 提交。并发重交得到版本 1 和 2，历史源码、原包下载、文件混配、截止、失败回滚与事件重放测试均通过。生产 F1 容量和持久 E1 接收方仍待对应域确认。

2026-12-14 按[联调说明](../../../backend/mvstudy/domains/submissions/README.md)配置 PostgreSQL 16，设置独立 TEST_DATABASE_URL 和 TASK09_TEST_DATABASE_URL。运行 `PYTHONPATH=backend python -m pytest backend/mvstudy/domains tests -q -rs`，338 passed。`npm run build --prefix frontend`、`python tools/check_layout.py` 均通过。

**并发验收（f4553e4）** 在 PostgreSQL 16 暂停未提交的 v2 写事务，通过 pg_blocking_pids 确认 v1 评分正在等待。放行 v2 后，评分返回 409 stale_submission，v1 原分与评语不变。移除评分锁的临时副本未通过此测试。上述全量命令复跑 339 passed。

**上传边界（dce4be7）** 正式应用默认配置下，Playwright 验证 524289 字节 ZIP 仍可预览源码并提示超限、禁用提交。重选 524288 字节 ZIP 后提交成功，第 1 版待批。全量回归 340 passed，前端构建及结构检查通过。未修改部署环境的容量设置。

**集成分支验收（2026-12-14）** 143452e 合入任务四 PR #30 的 1db00b8 与 ff54b0f，前置票 16 在本分支已完成。0ac48cc 通过正式发布、提交、批改 0 分、重交、拒绝旧版改分和同班账号隔离的连续测试。Playwright 复验列表第 2 版待批，第 1 版保留 0 分与原评语。

使用独立 PostgreSQL 16 测试库设置 TEST_DATABASE_URL 和 TASK09_TEST_DATABASE_URL，执行 `PYTHONPATH=backend python -m pytest backend/mvstudy/domains tests -q -rs`，346 passed。另通过 `npm run build --prefix frontend` 与 `python tools/check_layout.py`。本记录随 PR #31 合入主线。
