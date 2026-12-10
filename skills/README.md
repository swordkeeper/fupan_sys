# 项目 Skill 库

本项目自带的 WorkBuddy skill，随 Git 同步，换电脑可从这里恢复。

## M-复盘系统（技术名 `m-fupan-system`）

股票复盘的记录与展示 skill：用触发词把口述内容精炼后记入问题/每日陈述，生成并打开复盘看板。

- **源目录**：`skills/m-fupan-system/`
- **分发包**：`skills/dist/m-fupan-system.skill`
- **本机安装位置**：`~/.workbuddy/skills/m-fupan-system/`

### 安装（新电脑）

方式一，从项目源安装：

```bash
python skills/m-fupan-system/scripts/install.py
```

方式二，用 `.skill` 分发包：在 WorkBuddy 里导入 `skills/dist/m-fupan-system.skill`。

安装后重启 WorkBuddy 生效。用法见 `skills/m-fupan-system/SKILL.md`。
