# 23 — 登录后找回自己的粘贴评审

**Parent:** [7 号 Spec](../../../docs/task-07-spec.md) · [共享契约与关闭规则](../../../docs/development.md)

**What to build:** 把现有粘贴能力接入正式平台 R1/R2；记录结果、规则版本、创建者与时间，重启后仍可取回。独立原型的原用法保留。

**Blocked by:** [01 — 从空库登录并识别所属班级](01-login.md)；[07 — 从已有工作台定位裸 except 与未定义名称](07-review-code.md)

**Status:** done

- [x] 创建后重启正式服务，原账号读到同一建议；其他人用该编号得 404。
- [x] 仅保存结构化建议和来源标识；无效语言、空输入、超限返回原错误结构，页面解除加载。
- [x] 正式身份与数据库接入后，沿用现有 review 域的规则，核对正式入口与本地演示对同一段代码的规则编号和位置。

**合入记录：** [PR #15](https://github.com/chiffontopia/MVStudy/pull/15) 已合入 `main`，实现提交 `f320e7e`，合并提交 `7d96a0b`。数据库新增 `0003_review_records`，目前只接受粘贴模式。

**验收证据（PR #15 实现分支，隔离 PostgreSQL 16）：**

- `python -m pytest tests/test_private_review.py -q`：3 项通过。通过新建 Flask 应用验证原账号可查回同一份评审、其他账号和未知编号均为 404、匿名请求为 401。
- 同一套测试验证源码不入库、非法请求及 512 KiB 上限返回原错误结构、正式与演示入口的规则编号和行号一致。
- 全量 `pytest -q`：211 项通过；`python tools/check_layout.py`、`alembic check`、正式和演示两种前端构建均通过。
