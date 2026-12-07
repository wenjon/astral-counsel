# Design

## Context

LuckPlusOne 当前是 WordPress 7.1.5，使用 GeneratePress 3.6.1，已启用
WooCommerce、Polylang 和 WP Super Cache。站点目前只有默认文章、商城
基础页面和空导航，没有既有 Astral Counsel 实现。

Oracle 主机可运行 Python、PHP-FPM、Nginx 和 Codex CLI。模型 mandate 原为
OpenRouter 的 `dots-studio/dots-3-note-preview:free`，该模型于 2026-11 被 OpenRouter
永久下架（404），已显式更新为 `liquid/lfm-3-1.7b:free`（见 HANDOFF Gate 4）。服务器还具备
`tavily-search` 技能和可用 API Key。完整设计约束见
`docs/superpowers/specs/2026-11-23-astral-oracle-design.md`，行为契约见本 change
的四个 capability specs。

## Goals / Non-Goals

**Goals:**

- 在不修改 GeneratePress 主题的前提下交付完整占卜频道。
- 使用确定性的西方星盘计算支撑模型输出。
- 将模型凭据、管理员凭据和公开 WordPress 配置隔离。
- 匿名会话与可选 Google 身份可平滑关联。
- 知识文章默认完全不可见，仅对特定浏览器会话开放。
- 中英文静态界面和模型多语言回复互不干扰。
- 提供可重复部署、测试、备份和回滚流程。

**Non-Goals:**

- 不在首版实现 Apple、Facebook、Microsoft 或其他 Provider。
- 不保留普通用户的邮箱/密码身份路径。
- 不把 FastAPI 暴露到公网，也不让 WordPress 直接持有 OpenRouter Key。
- 不使用 SaaS 占星或聊天平台。
- 不复制来源文章原文，不把来源信息写入默认模型提示词。
- 不修改购物、主题或既有业务模块中与身份无关的行为。

## Decisions

### 1. 独立插件与独立本机服务

WordPress 插件只负责页面、REST、身份、会话、内容和权限；星盘与模型调用由
`astral-oracle.service` 处理。选择此方案而不是把 Python 计算逻辑嵌入主题，原因
是主题升级不会破坏占卜逻辑，Python 天文库依赖也不会污染 PHP 请求。

备选方案：

- GeneratePress 子主题内嵌全部逻辑：部署简单，但耦合和升级风险过高。
- 第三方 SaaS：上线快，但无法满足指定模型、来源隐藏和私有数据要求。

### 2. 直接调用 OpenRouter，而不是每次执行 Codex CLI

服务通过 OpenRouter Chat Completions 调用与 Codex 当前配置一致的模型。选择直接
HTTP 而不是 `codex exec`，原因是响应延迟更低、输出契约更稳定，也不会把用户输入
交给具备本地工具能力的 Agent 运行。

部署时从受保护配置提供：

```text
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
OPENROUTER_MODEL=liquid/lfm-3-1.7b:free
OPENROUTER_API_KEY=<protected>
```

不自动回退其他模型。`OPENROUTER_BASE_URL` 和 `OPENROUTER_MODEL` 只接受上面这两个
固定值：任何覆盖都会在启动校验中被拒绝，并点名是哪一项设置出了问题。若免费模型
下线，先更新服务代码里的指定模型常量，再重新部署。
Google OAuth、管理员入口标识和本机服务 URL 使用独立的
`/etc/luckplusone/wordpress.php` 受保护配置，不放入 FastAPI 环境文件。

### 3. Swiss Ephemeris + Nominatim + 历史时区

星盘计算采用 `pyswisseph`，回归黄道、Placidus 宫位、地心行星位置和紧密度相位。
城市解析采用带 User-Agent、缓存和速率限制的 Nominatim；历史时区使用
`timezonefinder` 与 `zoneinfo`。完整模式必须提供本地出生时间，快速模式使用当地
正午并对 Rising 与宫位降级。

备选方案：

- 只由模型推算星座：成本最低但无法满足“真实星盘”。
- 浏览器端星盘库：可减少服务，但算法依赖前端、隐私与一致性较差。

### 4. 匿名会话 + Google-only 客户身份

占卜会话表使用随机公开令牌和匿名 `user_id = NULL`。Google 登录成功后更新当前
会话的 `user_id`，从而继续对话并显示名字。Google 身份通过服务端 authorization
code + PKCE + state 验证，使用 Google `sub` 的带盐哈希作为主键。

前台禁用本地账户表单，但 WordPress 管理员保留私密应急密码入口。备选方案为
第三方社交登录插件，因额外依赖、隐私和 UI 耦合不采用。

### 5. 面向 Provider 的身份表

`astral_identities` 以 `(provider, provider_subject_hash)` 唯一约束。首版只允许
`google`，但未来 Provider 不需要迁移会话表或 WordPress 用户表。

不以邮箱为唯一身份键，避免不同 Provider 的同邮箱覆盖或错误关联。

### 6. 隐藏内容与会话级来源模式

英文文章保存在 `astral_note` 私有内容类型，设置不可公开查询、不可搜索、
不可 REST 暴露，并不进入 RSS、导航和 sitemap。默认页面不渲染面板，模型提示词
和 REST 响应不含来源数据。

仅当 URL 参数 `astral_sources=1` 时，浏览器写入 `sessionStorage`
`lpoAstralSources=1`；`0` 清除。选择 sessionStorage 而不是服务器用户选项，原因
是状态不跨浏览器会话、不写入用户档案且无需管理界面。

### 7. Polylang 路由与独立模型语言

Polylang 管理 `/astralcounsel/`、`/zh/astralcounsel/`、导航和语言切换。静态文案通过
`.pot/.po/.mo` 与 `wp_set_script_translations` 本地化。模型语言只由最后一条用户
消息决定，不读取页面 locale 作为回复语言。

备选方案是自建 locale 路由，但与站点已有 Polylang 能力重复。

### 8. 原生主题无关的前端

插件提供短代码页面和自包含 JavaScript/CSS，使用 `wp_localize_script` 传递 REST
URL、nonce、locale、登录状态和显示名。视觉资产进入插件 `assets/`。不依赖页面
构建器或 Elementor。

### 9. 私密管理员入口

应急入口标识是部署时生成的高熵随机值，存放在 `/etc/luckplusone/` 受保护配置。
插件提供独立登录处理器，不注册为可发现的公开 REST 路由。未认证访问默认
`/wp-login.php`、`/wp-admin/` 登录或错误入口返回统一的 404，并对按 IP 的失败
尝试限频。WP-CLI 通过 SSH 保留为最终恢复通道。

### 10. 项目文件结构

```text
plugin/luckplusone-astral-oracle/
  luckplusone-astral-oracle.php
  includes/
    class-plugin.php
    class-rest-controller.php
    class-session-repository.php
    class-google-auth.php
    class-auth-controller.php
    class-admin-entry.php
    class-commerce-gate.php
    class-knowledge-notes.php
    class-knowledge-panel.php
    class-localization.php
  assets/
    css/oracle.css
    js/oracle.js
    js/knowledge-mode.js
    images/astral-counsel.webp
    templates/myaccount-google-login.php
  languages/
    luckplusone-astral-oracle.pot
    luckplusone-astral-oracle-zh_CN.po
    luckplusone-astral-oracle-zh_CN.mo

services/astral-oracle/
  pyproject.toml
  app/main.py
  app/settings.py
  app/chart.py
  app/chart_terms.py
  app/geocoder.py
  app/model.py
  app/prompts.py
  app/schemas.py
  app/policy.py
  app/{safety,determinism,language}_data.py
  tests/

tests/plugin/
tests/e2e/
deploy/
  systemd/astral-oracle.service
  nginx/luckplusone-auth.conf
  scripts/
```

插件按职责拆分：REST、会话、OAuth、管理员入口、知识内容和本地化不得集中在单一
巨型文件。FastAPI 服务按天文、地理、模型、提示词和数据结构拆分。

### 11. 数据与接口

新增表：

- `{prefix}astral_sessions`：公开令牌哈希、模式、locale、可选 `user_id`、星盘、
  历史、阶段、轮次、IP 哈希和时间戳。
- `{prefix}astral_identities`：Provider、Provider Subject 哈希、WordPress 用户。

主要 REST：

```text
POST /wp-json/luckplusone/astral/v1/sessions
GET  /wp-json/luckplusone/astral/v1/sessions/{token}
POST /wp-json/luckplusone/astral/v1/places
POST /wp-json/luckplusone/astral/v1/sessions/{token}/messages
POST /wp-json/luckplusone/astral/v1/sessions/{token}/reading
POST /wp-json/luckplusone/astral/v1/sessions/{token}/associate
GET  /wp-json/luckplusone/auth/v1/me
POST /wp-json/luckplusone/auth/v1/logout
GET  /wp-json/luckplusone/auth/v1/google/start
GET  /wp-json/luckplusone/auth/v1/google/callback
```

注：`POST /logout` 已于 2026-12-07 实现（TDD，本地 shim + 主机 `wp eval-file` 双绿）：
需要有效 REST nonce（action `lpo_auth_logout`），销毁当前登录会话；匿名调用为无操作。

内部 FastAPI：

```text
POST /geocode
POST /chart
POST /chat
POST /reading
GET  /health
```

### 12. 错误、缓存和流式回退

WordPress REST 对浏览器流式输出带 `X-Accel-Buffering: no` 代理本地 SSE。如果
PHP 或 Nginx 无法保持流，前端使用完整响应并逐字显示，不改变消息内容。

模型 JSON 失败允许一次修复；最终报告 JSON 仍失败时不展示部分报告。FastAPI
超时为 45 秒，WordPress 总超时为 60 秒。

### 13. 测试策略

- Python `pytest` 覆盖星盘 fixture、时区、快速模式、提示词和模型错误。
- PHP 集成测试通过 WP-CLI 覆盖建表、REST、管理员入口、身份映射和知识隐藏。
- Node Playwright 覆盖匿名、多轮、Google 模拟回调、双语言和来源参数。
- 部署后使用真实站点验证，但 OAuth 自动化测试使用本地模拟 Provider，不依赖
  生产 Google 账户。

## Risks / Trade-offs

- 免费模型可能下线或限流 → 模型名固定为指定模型（环境变量覆盖在启动时被拒绝），
  显示可重试错误，不在请求中静默切换。
- Google-only 登录可能导致用户失去账户访问 → 管理员人工恢复，后台保留私密
  密码入口和 WP-CLI。
- Nominatim 可能限流或不可用 → 强制缓存、User-Agent、低并发和明确重试提示。
- Swiss Ephemeris 在 ARM64 上可能缺少预编译包 → 先验证 wheel；不可用时使用
  官方源码构建并记录版本。
- PHP 流式响应可能被缓存或缓冲 → 发送禁用缓存和代理缓冲响应头，并提供缓冲回退。
- 隐藏来源仍可能通过备份、管理员或泄漏参数被发现 → 内容设为私有，参数不写入
  站点配置、不进入 sitemap 和公开日志；该模式明确是受限展示而非强访问控制。
- sessionStorage 仅限浏览器会话 → 符合需求，但不会跨设备或跨浏览器保留。
- Google 首次登录后可能不再返回姓名 → 首次登录即持久保存显示名。
- WooCommerce 与评论配置影响既有用户路径 → 上线前备份设置并在回滚时恢复。
- 站点磁盘仅剩约 12 GB → 不下载大型模型，只安装小型 Python 依赖和必要资产。

## Migration Plan

1. 备份数据库、`wp-content`、Nginx、WooCommerce/评论设置和 systemd 状态。
2. 先部署 FastAPI 服务与 `pytest` 健康检查，不接管站点请求。
3. 部署插件但先停用，运行表结构、OAuth 和隐藏内容单元测试。
4. 配置 Google OAuth 凭据与管理员应急入口，验证公开入口 404。
5. 激活插件，创建双语言页面和导航，关闭游客结账与匿名评论。
6. 导入私有英文文章，运行浏览器端到端测试。
7. 完成真实 Google 登录、匿名聊天、来源参数和安全检查后开放。

回滚时先停用插件与 `astral-oracle.service`，恢复 WooCommerce/评论和登录路径
配置，再按需恢复两张 Astral 表和 `astral_note` 文章。GeneratePress 主题保持
不变。

## Implementation Snapshot

截至 2026-11-29：

- Task 1 至 Task 10 全部完成（`tasks.md` 39/39），Task 3 在第 44 轮以两名全新只读
  复审者的 `CLEAN` 关闭；`openspec validate add-astral-counsel-channel --strict` 通过。
- Python 服务、WordPress 插件（会话表、REST 代理、Google 登录、管理员入口、私有
  知识内容、本地化、前端与商业权限）均已实现并部署到 Oracle 主机。
- 最近验证：`pytest services/astral-oracle/tests` 2194 passed、PHP 12 个测试文件全绿
  （RS256 改造后 44+24 项在本机离线桩与主机 `wp eval-file` 均全绿）、Playwright 16 passed。
- 线上站点仍显示 `LuckPlusOne is coming soon`（按要求保留），占卜页
  `/astralcounsel/` 与 `/zh/astralcounsel/` 为 `200`（2026-11-29 由 `/oracle/` 改名）。
- 真实 Google 登录仍待用户配置 OAuth 凭据；`verify_id_token()` 已完成 Google JWKS 的
  RS256 验签（2026-11-29，见 `HANDOFF.md` 的 Gate 4）。

完整交接状态、未关闭问题和推荐顺序见 `HANDOFF.md`。
