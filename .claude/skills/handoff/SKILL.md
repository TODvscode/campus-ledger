---
name: handoff
description: 当用户说“收工”或“交接”时使用。更新 docs/HANDOFF.md 记录当前进度和下一步，运行 pytest 检查代码，并提醒用户提交 git commit。
---

# 收工 / 交接流程

触发词：用户说“收工”或“交接”。

收到触发词后，按下面的顺序实际执行，不要只做口头汇报。

## 1. 更新 `docs/HANDOFF.md`

先读取以下信息，根据实际状态判断进度，不要凭记忆猜测：

- `docs/plan.md`：任务的完成情况和下一步计划。
- 现有的 `docs/HANDOFF.md`（如果存在）。
- `git status --short` 和最近的 `git log`：确认已改动和已提交的内容。
- 相关代码和测试文件：确认功能是否真的已经完成。

如果 `docs/HANDOFF.md` 不存在，就创建它。使用以下结构：

```markdown
# 交接文档

更新时间：YYYY-MM-DD

## 当前进度

- 已完成：
- 正在做：
- 涉及文件：

## 下一步

1.
2.

## 验证状态

- pytest：
- 未决问题 / 注意事项：
```

要求：

- “当前进度”写明做到哪了、哪些功能可用。
- “下一步”写成可以直接开始做的具体任务，不要写“继续开发”这类空话。
- 进度只写进 `docs/HANDOFF.md`，不要写进 `AGENTS.md`。

## 2. 运行 pytest

在项目根目录运行：

```bash
.venv/Scripts/python.exe -m pytest -q
```

如果项目虚拟环境不可用，改用 `python -m pytest -q`，并在结果中说明使用了哪个解释器。

检查结果：

- 全部通过：在 `docs/HANDOFF.md` 的“验证状态”中记录“pytest 全部通过”，然后进入第 3 步。
- 有失败：记录失败的测试名和关键错误，更新 `docs/HANDOFF.md` 的“验证状态”，明确告诉用户需要先修复、暂不建议提交。
- 没有收集到测试或测试命令无法运行：如实说明原因，不要声称测试通过。

## 3. 提醒用户提交 git commit

展示当前改动概况：

```bash
git status --short
git diff --stat
```

提醒用户提交，并根据 `AGENTS.md` 的建议给出 commit message，例如：

```text
feat: 完成 add 和 list 命令
fix: 修正 stats 月份边界问题
test: 补充 export CSV 编码测试
docs: 更新交接文档
```

注意：

- 只提醒和给出建议，不要自动执行 `git commit`，除非用户明确要求。
- 如果 pytest 失败，先提醒修复问题，再建议提交。
