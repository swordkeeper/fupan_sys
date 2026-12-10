# AGENTS.md — WorkBuddy 项目初始化配置

> 本文件是 `fupan_sys` 项目给 WorkBuddy 的项目级配置。换电脑后 clone 仓库，先读本文件。

## 1. 项目身份

- **项目名（英文 / 仓库名）：** `fupan_sys`
- **中文名：** 复盘系统
- **项目根：** `E:\fupan_sys`（换电脑后以 clone 出来的目录为唯一项目根）
- **用途：** A 股复盘系统；具体功能范围以用户后续需求为准，不在本文件里臆测。
- **约定：** 所有代码、文档、记录只写在项目根内，不在 WorkBuddy 默认工作目录另建副本。

## 2. Git 信息

- **本地分支：** `main`，已跟踪 `origin/main`
- **远端（推送用，SSH）：** `git@github.com:swordkeeper/fupan_sys.git`
- **网页地址（HTTPS 浏览用）：** https://github.com/swordkeeper/fupan_sys
- **推送方式：** 使用本机 SSH 密钥 `~/.ssh/PC_GITHUB`（已验证可认证为 swordkeeper）。本机 HTTPS 推送因凭据/代理问题失败，统一走 SSH，不要改回 HTTPS remote。
- **首次提交：** `248b954 first commit`

## 3. 新会话接手顺序

1. 读 `AGENTS.md`（本文件）
2. 读 `.workbuddy/memory/MEMORY.md`
3. 读 `docs/互动记录/互动流水.md` 最近若干条
4. 再开始执行或回答

## 4. 固定协作规则（每次都必须执行，跨电脑生效）

1. **每句话都要记：** 用户每次互动——需求、修改、bug、问题、纯提问——在动手或回答**之前**，先往 `docs/互动记录/互动流水.md` 追加一条。
2. **纯提问只答不改：** 纯提问也要记录，但明确标注「只答不改」，不擅自改代码/文档。
3. **记录内容：** 时间、用户原话（简述）、处理方式、结果（简短）。
4. **只追加不覆盖：** 互动流水是 append-only，禁止重写或删除历史条目。
5. **Git 同步：** 完成文件变更后提交到本地 `main`；推送按用户指示执行（remote 已配好，无需登录）。本配置与互动流水本身必须纳入 Git，保证换电脑后仍在。
6. **路径唯一：** 不再使用 WorkBuddy 默认工作目录 `C:\Users\...\WorkBuddy\fupan_sys` 存项目内容；它只是会话临时工作区。
