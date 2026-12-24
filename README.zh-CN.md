<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/assets/logo/signature-dark.svg">
    <img src=".github/assets/logo/signature-light.svg" alt="aidd-notch 标志：一只啄木鸟的头，带有缺口的红色羽冠和红色的喙" height="100">
  </picture>
  <br>
  <a href="https://github.com/praticis/aidd-notch/actions/workflows/ci.yml"><img src="https://github.com/praticis/aidd-notch/actions/workflows/ci.yml/badge.svg?branch=main" alt="main 分支的 CI 状态"></a>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.zh-CN.md">简体中文</a>
</p>

<!-- translation of README.md, git blob b151e6eb76f4acb000f97c1613f5dc3e80a62d4a -->

> 本页译自[英文原文](README.md)；两者不一致时，以英文为准。

**aidd-notch 把项目的计划作为数据保存。** 路线图中的条目、每个条目的执行卡和工作的状态都保存在 TOML 文件中；人阅读的 Markdown 页面由它们生成；一条命令就能说明工作进展到了哪里。

它面向跨越多个会话、由人和 AI 智能体共同完成的工作：工作的顺序、每个条目的状态和下一步都必须保存在仓库中，后来者读到它们，就能接着做下去。

**现状：尚处早期。** 目前还没有发布版本，格式仍可能变化。本项目用这个工具在仓库根目录维护自己的路线图，哪些已经完成、工作进展到了哪里以及接下来做什么，都写在 [`pages/STANDING.md`](pages/STANDING.md)（英文）。

## 目录

**参考**

- [它的样子](docs/zh-CN/example.md)：示例项目中的一个条目，以及一张执行卡中的一个步骤。
- [组成部分](docs/zh-CN/pieces.md)：条目、执行卡、状态和页面，以及它们各由谁来写。
- [命令](docs/zh-CN/commands.md)：每条命令做什么，以及它的退出码说明什么。
- [项目的 `notch.toml`](docs/zh-CN/notch-toml.md)：它的文件夹、语言、标签、切片和仓库。
- [`check` 能发现什么](docs/zh-CN/check.md)：每一类问题，从数据的结构到妨碍写入的情形。
- [状态](docs/zh-CN/state.md)：`step` 和 `close` 写入什么、锁，以及承诺了什么。
- [页面文件夹](docs/zh-CN/pages-folder.md)：`render` 删除什么、保留什么，以及什么会妨碍写入。
- [值可以包含什么](docs/zh-CN/values.md)：文本的限制，以及页面如何显示它。

**本项目**

- 由工具维护的本项目路线图，以及接下来做什么：[工作进展](pages/STANDING.md)（英文）。
- [参与贡献](docs/zh-CN/CONTRIBUTING.md)：如何运行测试，以及改动如何进入项目。
- [安全](docs/zh-CN/SECURITY.md)：如何私下报告漏洞；切勿在公开 issue 中报告。
- MIT，适用于代码和标志：[许可证](LICENSE)（英文）。

## 快速开始

需要 Python 3.11 或更高版本。本项目在 Linux 上用 3.11、3.12、3.13、3.14 和 3.15 进行测试。如果它依赖的 `cmarkgfm` 没有现成的安装包（例如目前在 Python 3.15 上），`pip` 会编译它，这需要 C 编译器。目前还没有发布版本，所以请从本地克隆安装（如果 Python 环境由外部管理，如 PEP 668 所述，请先创建并激活虚拟环境，再运行 `pip install .`）：

```bash
git clone https://github.com/praticis/aidd-notch.git
cd aidd-notch
pip install .
aidd-notch --root examples/shelf status
aidd-notch --root examples/shelf check
```

再来看工作进展到了哪里：

```console
$ aidd-notch --root examples/shelf status
Done: B1
In progress:
  B2 (2 of 4 steps); next step: 3. Withdraw a book without erasing its history.
Can start: B3 (has a card)
Waiting: B4 ← B2, B3; E1 ← B4; E2 ← E1
Sketches (no `done_when`): B5, E3
No card: B4, E1, E2
```

`examples/shelf` 是一个虚构的项目：两个系列中的八个条目，以及三张执行卡（一张已关闭，一张进行中，一张已写好但尚未开始）。它的 `pages/` 文件夹保存 `render` 生成的内容。`examples/estante` 是它的西班牙语孪生项目，文件夹名称不同，也有自己的标签，都在它的 `notch.toml` 中给出；这个文件还列出了它的切片，并声明了第二个仓库。这个示例的条目中，有一个是在没有执行卡的情况下关闭的，还有一个关闭时每个仓库各记了一个提交。在本仓库的检出中，`./notch status` 无需安装任何东西，就会用检出中的工具对本项目自己的路线图执行。

## 工作原理

1. 路线图中的一个条目说明要做什么、何时算完成；如果是草案，则说明它还缺什么才能有终点。条目位于 `roadmap/<family>.toml`。
2. 它的执行卡说明如何做：一步一步，每一步都附带它留下的证据，位于 `cards/<ID>.toml`。
3. `step` 勾选一个步骤，`close` 关闭条目，都写入 `state/<ID>.toml`：只有工具写入状态，人只能手动删除一条记录。
4. `render` 根据数据写出 Markdown 页面，`check` 指出哪些地方不成立，从数据的结构到页面。
5. `status` 说明哪些已完成、哪些在进行中及其下一步、哪些可以开始、哪些在等待。
