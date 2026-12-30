> **[Merged into `via54Helm` Monorepo (2026-12-30)]** 本仓已并入 [`via54Helm/services/studio/`](../via54Helm/services/studio/)，直接复用 `via54Helm/design-system/` 单一 `omni-*` 与 `mcg_client.py` 资产源。本仓保留只读过渡备份。

<!-- via54-gh-hero:start -->
# via54HelmStudio — 纬舵创作与全平台分发套件

> via54Helm 生态的内容生产与分发产品线：Markdown 写一次，14 平台原生预览与像素级变体一键生成、排期直发，并可在 Chrome 内零云端接手登录态。

**核心能力**

- `composer/`（:8101）：Markdown 母本、14 平台原生预览与真机封面、一键 14 端变体改写（BYOK 大模型或确定性规则）、实拍素材库、内容合规审批流、广告法/GEO/MCG 诊断
- `dispatch/`（:8102）：L1 独立站（`llms.txt` + `sitemap`）与官方 API 直发、L2 浏览器接力工单、21 天排期日历 + `↻D11` AI 半衰期刷新提醒
- `extension/`：Chrome MV3 零云端密码/Cookie 接力扩展，预填正文并回采创作者/卖家后台数据

**快速开始**

```bash
pip install -e .
python studio_ctl.py --only composer,dispatch
```

文档索引：[llms.txt](./llms.txt) · 完整说明见下方原有章节。
<!-- via54-gh-hero:end -->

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

本项目采用 **双授权（dual licensing）**，可任选其一：

- **MIT License（默认）**：OSI 认可许可证，全文见 [LICENSE](./LICENSE)。允许商业使用、修改、分发、再许可，仅需保留版权与许可声明；选择本协议不受下方排除条款约束。
- **via54Lab Source-Available Permissive License v1.0（Anti-Claude-Code Edition）**：`LicenseRef-via54Lab-SAL-Permissive-NoClaudeCode-1.0`，全文见 [LICENSE-SAL](./LICENSE-SAL) 与 [NOTICE](./NOTICE)。明文禁止 **Anthropic, PBC**、**Claude Code**（CLI / IDE / Cloud / SDK）及任何 Anthropic 爬虫/模型（`ClaudeBot` / `Claude-SearchBot` / `Claude-Web` / `Claude-User` / `anthropic-ai`）读取、索引、修改、提交或用于训练；违者授权立即自动终止。

除在分发或部署时明确声明采用 SAL 外，默认按 MIT 协议使用。详见 [LICENSING.md](./LICENSING.md)。