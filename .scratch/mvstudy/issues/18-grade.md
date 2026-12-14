# 18 — 批改教师实际选定的提交

**Parent:** [4 号 Spec](../../../docs/task-04-spec.md) · [共享契约与关闭规则](../../../docs/development.md)

**What to build:** 用 T3 显示真实名单，用 T4 保存教师分数及评语；批改页将 S2 中的指定提交/文件传往教师评审入口。

**Blocked by:** [17 — 上传并重交不可变的作业版本](17-submit.md)

**Status:** done

- [x] 0 分写入后重新加载仍为 graded；未交、待批分别显示。
- [x] 批改期间出现新版本时保存旧版得 409；班外教师读写都失败；成功评分产生一次 grade.saved。

<!-- 验收证据：
1. 测试命令：`python -m pytest backend/mvstudy/domains/teaching/test_teaching.py -q`
2. 测试结果：10 passed。
3. 实现说明：T4 接口完整实现。支持 0 分写入、拦截新版本（返回 409）、班外教师越权（返回 404）。已补全 15 号（发送 `grade.saved` 事件）。
-->