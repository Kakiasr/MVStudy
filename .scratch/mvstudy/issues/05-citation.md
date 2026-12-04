# 05 — 从教学材料定位一条可引用证据

**Parent:** [5 号 Spec](../../../docs/task-05-spec.md) · [共享契约与关闭规则](../../../docs/development.md)

**What to build:** 用自制课程材料建立可调用的切分与关键词检索基线，按用户能读的材料返回出处，供课程题集对照。

**Blocked by:** None — can start immediately

**Status:** done

- [x] 讲义定位到章节、代码到函数、notebook 到单元格；习题与答案分别授权。
- [x] 同一题教师可找到教师材料，学生的候选集合只含可见材料；无命中返回缺依据。

**验收证据：** 集成分支 `feat/task05-citation`（PR #6 已合入 main）；实现提交 `90da4c8`。在 Python 3.13、`PYTHONPATH=backend` 下运行 `python -m unittest mvstudy.domains.knowledge.test_citation -v`：9 项通过；全量回归（含 review 模块）12 项通过；`python tools/check_layout.py` 通过；pyflakes 无告警。

以自制讲义/代码/notebook/习题答案为材料，验证按章节、函数、单元格、段落切分并附带 locator；按身份过滤可见材料（学生不可见 staff 答案），无命中返回 insufficient_evidence。Q1 为抽取式检索基线，向量检索（pgvector）与图像/训练曲线理解留待 21/31 号票。
