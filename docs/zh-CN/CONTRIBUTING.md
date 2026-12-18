<!-- translation of CONTRIBUTING.md, git blob ba0c7e62751ea6a17d6bbfdd823ec47ae9d85df3 -->

# 为 aidd-notch 做贡献

> 本页译自[英文原文](../../CONTRIBUTING.md)；两者不一致时，以英文为准。

任何人提交拉取请求要遵守的规则，都在 [`AGENTS.md`](../../AGENTS.md)（英文）：

- 适用于每个拉取请求：[每项改动](../../AGENTS.md#every-change)（英文）。
- 适用于维护者以外的人提交的拉取请求：[来自外部的拉取请求](../../AGENTS.md#a-pull-request-from-outside)（英文）。

项目内部成员做的改动有哪些要求，AGENTS.md 里也写了。本页说明从哪里开始。

## 什么有帮助

- **缺陷**：提交一个 issue，写明你运行的命令、它打印了什么（`check --json` 以数据形式给出问题）以及你预期的结果。把某个示例项目的副本精简到只剩这个案例，帮助最大。
- **格式无法满足的需求**：提交一个 issue，按原则的要求把它作为一项能力提出，并附上示例项目中的一个案例，见[原则](../../AGENTS.md#principles)（英文）。
- **误导人的句子**（在 README、`docs/` 或某个页面中）：提交一个修正它的拉取请求。改动有翻译的页面（README、`docs/` 中的页面、本指南或安全策略）时，要一并带上它的翻译，即 `README.<lang>.md` 和 `docs/<lang>/` 中的翻译，或者请维护者来补上。

## 改动之前

- 如何安装、运行测试和检查示例：[如何运行和测试](../../AGENTS.md#how-to-run-and-test)（英文）。
- 代码的各个部分在哪里：[布局](../../AGENTS.md#layout)（英文）。
- 一个改动必须满足什么，以及项目内部成员做的改动有哪些要求：[面向贡献者](../../AGENTS.md#for-contributors-people-or-agents)（英文）。
- 本项目路线图中的条目如何关闭：[条目如何关闭](../../AGENTS.md#how-an-item-closes)（英文）。
- 工作进展到了哪里，以及接下来做什么：[`pages/STANDING.md`](../../pages/STANDING.md)（英文）。

## 你自己的拉取请求

- 运行 CI 会运行的那些命令，并在推送之前运行 `python tools/check_pull_request.py --range upstream/main..HEAD --title "…"`；其中 `upstream` 是本仓库的远程仓库，因为 fork 的 `main` 可能落后于它。CI 运行的内容见[如何运行和测试](../../AGENTS.md#how-to-run-and-test)（英文）。
- GitHub 的网页编辑器会为提交签名，但它建议的提交标题 `Update <file>` 要换成符合提交规则的标题。
- 来自 fork 的拉取请求，每次运行 CI 都要等维护者批准；存在合并冲突的拉取请求不会运行任何检查。
- 带有翻译的改动，每份翻译都要由一个没有写它的 AI 智能体用该翻译的语言审阅，拉取请求的描述要写明每份翻译由谁审阅、审阅的是哪个提交。没有翻译时，维护者会请你补上，只请一次；如果你说无法提供，或 14 天内没有答复，维护者可以把翻译加到你的分支上。如果是 14 天内没有答复，维护者还可以把你的拉取请求设为可供审阅。请让拉取请求保持对维护者编辑开放：这是 GitHub 的一个复选框，让对本仓库有写入权限的人可以向该拉取请求的分支推送，你个人账号下的 fork 有这个选项。
