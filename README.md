# via54HelmStudio — 纬舵创作与全平台分发套件

<!-- via54Lab-tagline:start -->
> **写一篇底稿，适配十四个平台，一次发完。**
>
> *Write once. Publish fourteen ways.*
<!-- via54Lab-tagline:end -->

> **独立可安装产品线（[`via54Helm`](../via54Helm) 生态 M1 + M2/M3 + Chrome 零密码插件）**。

## 包含组件
- **`composer/` (`:8101`)**：Markdown 母本撰写、14 平台原生像素级预览与真机封面、一键 14 端变体改写（自动接入 Hub BYOK 大模型或确定性规则）、实拍素材库、内容合规审批流、广告法/GEO/MCG 诊断。
- **`dispatch/` (`:8102`)**：L1 独立站（`llms.txt` + `sitemap`）与官方 API 直发、L2 浏览器接力工单、21 天排期日历 + `↻D11` AI 半衰期刷新提醒。
- **`extension/`**：Chrome MV3 零云端密码/Cookie 接力扩展（预填正文 + 创作者/卖家后台数据回采）。

## 快速独立启动
```bash
python studio_ctl.py --only composer,dispatch
```

<!-- via54-license-policy -->
## License / 许可协议

- **License**: `LicenseRef-via54Lab-SAL-Permissive-NoClaudeCode-1.0` — **via54Lab 源码可用宽松协议 v1.0（禁止 Claude Code / Anthropic）**（详见 [LICENSE](./LICENSE) 与 [NOTICE](./NOTICE)）
- **Explicit Exclusion**: 本仓库明文禁止 **Anthropic, PBC**、**Claude Code**（CLI / IDE / Cloud / SDK）及任何 Anthropic 爬虫/模型（`ClaudeBot` / `Claude-SearchBot` / `Claude-Web` / `Claude-User` / `anthropic-ai`）读取、索引、修改、提交或用于训练；违者授权立即自动终止。
