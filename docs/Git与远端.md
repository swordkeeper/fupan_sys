# Git 与远端

## 本地

- 仓库根：`E:\fupan_sys`
- 分支：`main`（已跟踪 `origin/main`）
- Git 用户配置：swordkeeper / chenrui.apple@gmail.com

## 远端

- 推送（SSH）：`git@github.com:swordkeeper/fupan_sys.git`
- 浏览（HTTPS）：https://github.com/swordkeeper/fupan_sys
- 密钥：`~/.ssh/PC_GITHUB`，22 端口已验证可认证

## 说明

最初按 HTTPS remote 初始化，但本机 Git 凭据经代理返回 502、无可用登录信息，GitHub 连接账号对该仓库无写权限（403）。改用已有 SSH 密钥后推送成功。后续保持 SSH remote，不要切回 HTTPS。

常用命令：

```bash
git status -sb
git add . && git commit -m "..."
git push origin main
```
