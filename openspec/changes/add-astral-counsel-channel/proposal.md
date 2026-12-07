# Proposal

## Why

LuckPlusOne 目前只有 WordPress 默认内容和 WooCommerce 商店，缺少可重复访问、
具备西方占星特色且可匿名使用的咨询频道。该功能可以增加内容深度与用户互动，
同时用真实星盘计算和受限模型提示词避免纯粹随机生成，并将知识来源默认隐藏。

## What Changes

- 新增英文 `/astralcounsel/` 和中文 `/zh/astralcounsel/` 的 Astral Counsel 频道。
- 新增完整出生星盘与快速占卜两种模式，支持行星、Rising、宫位和主要相位。
- 新增匿名可用的多轮 AI 占星对话与六区块最终报告。
- 新增语言切换：默认英文，可选中文，界面翻译可继续扩展。
- 新增默认隐藏的英文知识文章与参考来源模式，仅通过
  `?astral_sources=1` 在当前浏览器会话开启。
- 新增 Google-only 前台客户登录；占卜、内容和购物车保持匿名，结账与留言要求
  登录。
- 新增不出现在公开界面的管理员应急密码入口，默认登录路径返回 404。
- 新增运行在 Oracle 主机上的本机 FastAPI 星盘与模型代理服务。
- **BREAKING** 前台普通用户不再提供邮箱/密码注册、登录或找回密码。
- **BREAKING** WooCommerce 游客结账和匿名留言将被关闭。

## Capabilities

### New Capabilities

- `astrology/consultation`: 西方出生星盘计算、快速占卜、多轮对话、最终报告与
  匿名使用边界。
- `identity/google-auth`: Google-only 客户登录、匿名会话关联、WooCommerce 与评论
  权限、管理员私密应急入口。
- `content/knowledge-notes`: 默认隐藏的英文知识文章、来源引用及浏览器会话级
  展示参数。
- `experience/localization`: 英文默认、中文可选、Polylang 路由与未来语言扩展。

### Modified Capabilities

（无现有 OpenSpec 能力需要修改。）

## Impact

- 新增 WordPress 插件 `luckplusone-astral-oracle`。
- 新增本地服务 `/home/ubuntu/services/astral-oracle` 与
  `astral-oracle.service`。
- 新增 WordPress 数据表 `{prefix}astral_sessions` 和
  `{prefix}astral_identities`。
- 新增私有内容类型 `astral_note`。
- 修改 Polylang 页面与导航、WooCommerce 结账和评论设置。
- 新增 Google OAuth 配置与受保护服务器凭据。
- 新增 Nginx 登录路径保护、限频和私密管理员入口。
- 使用 OpenRouter 模型 `liquid/lfm-3-1.7b:free`（原 `dots-studio/dots-3-note-preview:free` 已被 OpenRouter 下架，见 HANDOFF Gate 4）。
- 新增 Python、WordPress 和浏览器端到端测试。
