# 04 — 用四人班级展示批改名单

**Parent:** [4 号 Spec](../../../docs/task-04-spec.md) · [共享契约与关闭规则](../../../docs/development.md)

**What to build:** 用固定提交快照实现教师批改名单与版本选择；从一行进入评审时携带该行的提交及文件编号。

**Blocked by:** None — can start immediately

**Status:** done

- [x] 四人中分别展示 missing、pending、graded（含 0 分）；重新提交后高亮最新版本。
- [x] 从旧版本进入评审仍传旧 submission_id/file_id，保存评分时保留当前选择。

<!-- 验收证据：
1. 测试命令：`python -m pytest backend/mvstudy/domains/teaching/test_teaching.py -q`
2. 测试结果：10 passed。
3. 实现说明：T3 接口已联调 9 号同学真实提交表，`get_gradebook` 可正确返回 missing/pending/graded 状态，支持 0 分展示与最新版本高亮。
-->