# fupan_sys 项目级长期记忆

## 身份

- 项目名 `fupan_sys`，中文名「复盘系统」，项目根 `E:\fupan_sys`。
- Git：分支 main，跟踪 origin/main；远端 SSH `git@github.com:swordkeeper/fupan_sys.git`；网页 https://github.com/swordkeeper/fupan_sys。
- 首次提交 `248b954`。HTTPS 推送不可用，统一 SSH（`~/.ssh/PC_GITHUB`）。

## 铁律

- 用户每句话（需求 / 修改 / bug / 纯提问）先记一条到 `docs/互动记录/互动流水.md`，再执行或回答；纯提问只答不改。
- 所有项目文件只在项目根内写；换电脑 clone 后沿用同一套规则。
- 新会话先读 `AGENTS.md` → 本文件 → 互动流水最近条目。

## 两条专属信息流（2026-12-10 新增）

- **问题**：用户口述问题 → 精炼后写入 `问题记录/问题清单.md`，编号 `Q001` 递增；**不回答**。
- **每日陈述**：用户每日口述的行情认识/理解/事实 → 精炼后写入 `每日陈述/YYYY/MM/YYYY-MM-DD.md`，按日期归档；**不回答、不总结、不跨日关联**。
- **触发词优先（2026-12-10 用户约定）**：「记录问题 / 记录复盘问题 / 复盘问题」等 → 问题；「每日记录 / 记录观点 / 记录信息 / 记录每日信息 / 记录今日」等且不含"问题" → 每日陈述。触发词只是前缀、本身不入库，只记其后的实际内容；无触发词再按语义判断。
- 共同铁律：只精简口语、保留核心、不遗漏；不创造、不想象、不关联查找、不回答、不总结。无法归类时先问一句确认。
- 归入任一信息流后，仍按上方铁律在 `docs/互动记录/互动流水.md` 追加一条。
- 完整协议见 `docs/处理规范/口语精炼与记录协议.md`；需求见 `docs/需求规格/`。

## 项目 Skill

- 自带 skill「M-复盘系统」（技术名 `m-fupan-system`）：源 `skills/m-fupan-system/`，分发包 `skills/dist/m-fupan-system.skill`，安装到 `~/.workbuddy/skills/m-fupan-system/`（脚本 `scripts/install.py`）。触发词记录 + 生成并打开看板，跨电脑随 Git 恢复。详见 `skills/README.md`。
- **模式区分（2026-12-10）**：制作/完善系统时不调 skill；用户说「启动系统 / 执行系统」等表示要使用系统时，**默认加载 `m-fupan-system` skill** 辅助执行。分不清时先问一句。互动流水铁律始终生效。

详细规则见根目录 `AGENTS.md`；文档索引见 `docs/README.md`。
