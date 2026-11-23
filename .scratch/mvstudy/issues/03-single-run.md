# 03 — 运行一个预登记的本地教学样例

**Parent:** [3 号 Spec](../../../docs/task-03-spec.md) · [共享契约与关闭规则](../../../docs/development.md)

**What to build:** 为实验页接通本地样例执行器，用可再分发的小型图像算子贯通选图、输入参数、独立进程和产物。正式目录沿用这份执行契约。

**Blocked by:** None — can start immediately

**Status:** ready-for-agent

- [ ] 用一张已知像素的小图断言输出特征；只接受登记算子并按 A1 定义渲染参数。
- [ ] 输入越界时不启动进程；运行失败显示原因并可重试，界面可区分排队和完成。

## 交付记录（实现已提交，待 PR 合入后勾选并改 done）

- 实现提交：`71b0be5 feat(experiments): 实现算法登记与本地样例运行`（分支 feat/task-03）。
- 测试命令：`cd backend && PYTHONPATH=. python -m pytest mvstudy/domains/experiments -q`。
- 结果：11 passed。含已知 8×8 小图（左黑右白）断言边缘落在 x=3/4、越界与未知参数 400 且不产生运行记录、两人独立 run_id 且不可交叉读、失败带原因并可重试、queued/running 与 succeeded 可区分。
- 结构：`python tools/check_layout.py` 通过；`cd frontend && npm run build` 通过。
- 未闭合项：终态 `run.finished` 事件已定义并用 no-op publisher 占位，待 15 号票（8 号）交付 E1 `record_event` 后注入；不阻塞本票。
