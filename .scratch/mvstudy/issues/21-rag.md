# 21 — 从可见课程版本获得分层回答

**Parent:** [5 号 Spec](../../../docs/task-05-spec.md) · [共享契约与关闭规则](../../../docs/development.md)

**What to build:** 通过 Q1 完成索引、权限过滤、向量检索、带引用的回答与问答事件。测试用可控嵌入/生成器；正式适配器从环境取得模型配置。

**Blocked by:** [05 — 从教学材料定位一条可引用证据](05-citation.md)；[12 — 发布新版本并重开旧版](12-publish.md)；[15 — 幂等接收班级学习事件](15-events.md)

**Status:** done

- [x] 同版模型向量检索前三条；对有依据的题返回可定位引用，对无依据的题返回 insufficient_evidence。
- [x] 替换讲义版本后旧引用仍可读；教师答案在学生候选外，一次回答只计一次事件。

**验收证据：** 源分支 `feat/task21-rag`，实现提交 `79e8b61`（可控嵌入器 + 带版本索引 + 先过滤后打分的向量检索）、`4410877`（版本化引用 `citation.py`、问答事件幂等 `answer_events.py`、评测 harness `evaluation.py` + 每类 5 题的自制集 `eval_set.py`）。

测试命令与结果（Python 3.13、`.venv`、`PYTHONPATH=backend`）：
- `python -m unittest discover -s backend/mvstudy/domains/knowledge -p "test_*.py" -t backend`：18 passed（含 05 的 9 项 + 21 的 9 项）。
- `python -m unittest mvstudy.domains.analytics.test_events`：7 passed，确认 E1 幂等接口未被破坏。
- 自制评测集 `eval_set.py`（20 题，每类 5 题）：讲义 top-3 命中 4/5、代码 5/5、习题 4/5、无依据题 0/5 全部正确拒绝；关键词合计 9 → 向量 13。

覆盖：同版模型校验、权限过滤先于打分、命中带 `material_id`/`locator`；`(case_id, version)` 精确解析旧引用（换 v2 后 v1 引用仍可读），学生无权解析 staff 引用；`question.answered` 按固定 `event_id` 去重（重放 `inserted=false`），事件只含 E1 白名单元信息、无题干/答案原文；评测 harness 分类统计与两套方案对照。

**未决项（诚实标注，不构成本票验收）：** 当前用可控哈希嵌入器跑通骨架，它在"换说法"题上（讲义"高阈值确定强边缘" vs 提问"明显的边"）与关键词同为未命中——**不能证明语义优势**。按 5 号 Spec 的 Testing Decisions，语义优势的验证安排在 31 号票，用真实标注题集 + 获准嵌入模型（B3-520 服务器），属外部前置（5 号对接）。正式嵌入/生成器适配器从环境取配置，仍未接入。全量回归中 3 号票 experiments 域因 requirements 未声明 Pillow 报 1 error，与本票无关。
