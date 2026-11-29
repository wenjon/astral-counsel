# Tasks

## Handoff Gate

- 当前进度为 `39/39`，全部任务完成；Task 3 在第 44 轮以两名全新只读复审者的
  `CLEAN` 关闭，`openspec validate add-astral-counsel-channel --strict` 通过。
- 剩余收口工作见 `HANDOFF.md` 的 `Remaining Work`：真实 Google OAuth 凭据、把
  `verify_id_token()` 由 HS256 换成 Google JWKS 的 RS256，以及配好凭据后的真实站点
  登录验收。
- 当前实现快照、验证证据、风险和剩余工作顺序见 `HANDOFF.md`。

## 1. 基线与项目骨架

- [x] 1.1 创建 `deploy/scripts/backup-luckplusone.sh`，备份 WordPress 数据库、
  `wp-content`、Nginx、WooCommerce 和评论设置；验证脚本 dry-run 输出完整备份清单。
- [x] 1.2 创建 `plugin/luckplusone-astral-oracle` 与
  `services/astral-oracle` 目录、Python `pyproject.toml` 和 PHP 插件入口；验证
  `php -l` 与 `python -m compileall` 通过。
- [x] 1.3 创建 `tests/plugin`、`tests/e2e` 和 `deploy` 基础配置；验证
  `git status` 仅包含预期文件且 `openspec validate --strict` 仍通过。

## 2. 星盘与地理服务

- [x] 2.1 在 `services/astral-oracle/tests/test_chart.py` 写入已知星盘、南北半球、
  夏令时和快速模式测试；先验证测试因缺少实现而失败。
- [x] 2.2 实现 `app/chart.py` 的 Swiss Ephemeris 计算并验证全部星盘测试通过。
- [x] 2.3 在 `test_geocoder.py` 写入城市候选、歧义、缓存和限频测试；先验证失败。
- [x] 2.4 实现 `app/geocoder.py` 并通过城市、时区、缓存和错误测试。

## 3. 模型编排与提示词

- [x] 3.1 在 `test_prompts.py` 写入不可变星盘事实、单问题、多语言和来源隐藏测试；
  先验证失败。
- [x] 3.2 实现 `app/prompts.py` 并验证提示词安全与多语言测试通过。
- [x] 3.3 在 `test_model.py` 写入 OpenRouter 超时、额度、一次修复和 JSON 失败测试；
  先验证失败。
- [x] 3.4 实现 `app/model.py`、`app/schemas.py` 和 `app/main.py`，验证
  `pytest services/astral-oracle/tests` 全部通过且 `/health` 返回 200。

## 4. WordPress 数据与会话

- [x] 4.1 编写插件激活测试，验证 `astral_sessions` 表、索引和 24 小时清理任务；
  先验证失败。
- [x] 4.2 实现 `class-session-repository.php` 与安装/卸载逻辑，验证测试通过。
- [x] 4.3 编写匿名会话 REST 测试，覆盖 nonce、限频、城市错误、消息轮次和过期会话；
  先验证失败。
- [x] 4.4 实现 `class-rest-controller.php` 与本地 FastAPI 代理，验证 REST 测试通过。

## 5. Google-only 身份与管理员入口

- [x] 5.1 编写 OAuth 模拟测试，覆盖 state/PKCE、新用户、已有身份、无效回调和邮箱
  不泄露；先验证失败。
- [x] 5.2 实现 `class-google-auth.php` 与 `astral_identities` 映射，验证 OAuth
  测试通过。
- [x] 5.3 编写匿名会话关联和 Google-only 表单隐藏测试，验证匿名聊天、登录后姓名
  展示和禁止本地密码表单。
- [x] 5.4 编写管理员入口测试，覆盖默认 404、正确入口登录和 15 分钟 5 次失败限频；
  先验证失败。
- [x] 5.5 实现 `class-admin-entry.php` 与受保护入口配置读取，验证管理员测试通过。

## 6. 隐藏知识与内容导入

- [x] 6.1 使用 Tavily 生成并落盘六篇英文原创知识文章及来源元数据；验证每篇含
  700 至 1,100 字和至少两个来源 URL。
- [x] 6.2 编写 `astral_note` 私有内容类型测试，验证搜索、RSS、sitemap、公开 REST
  和直接 URL 均不暴露正文。
- [x] 6.3 实现 `class-knowledge-notes.php` 和导入脚本，验证私有存储测试通过。
- [x] 6.4 编写知识参数测试，验证 `astral_sources=1/0`、sessionStorage、刷新保留、
  语言切换保留和默认响应零泄露。
- [x] 6.5 实现知识面板渲染与英文文章/来源数据输出，验证知识参数测试通过。

## 7. 本地化与页面配置

- [x] 7.1 创建 `languages/*.pot`、中文 `.po/.mo` 与 JavaScript 翻译注册，验证英文
  默认和中文静态文案测试通过。
- [x] 7.2 编写 Polylang 页面、导航和语言切换测试，验证 `/astralcounsel/`、
  `/zh/astralcounsel/` 与 `EN | 中文` 路由行为。
- [x] 7.3 实现双语言页面注册和导航配置脚本，验证测试并使用 WP-CLI 输出页面 ID。

## 8. 占卜前端体验

- [x] 8.1 创建原创星盘位图 `assets/images/astral-counsel.webp`，验证图像非空白、
  适合桌面与移动裁切并满足视觉方向。
- [x] 8.2 编写浏览器测试，覆盖完整/快速录入、城市候选、匿名 3 至 6 轮、提前报告
  和六区块报告；先验证失败。
- [x] 8.3 实现 `assets/js/oracle.js` 的流式/缓冲渲染、会话恢复、错误重试和登录后
  接续，验证浏览器聊天测试通过。
- [x] 8.4 实现 `assets/css/oracle.css` 的桌面双栏、移动堆叠、焦点和对比度，验证
  320 px 至桌面视口无裁切或重叠。

## 9. 商业与评论权限

- [x] 9.1 编写 WooCommerce 游客结账和匿名留言阻止测试，验证失败。
- [x] 9.2 实现 Google 登录替换、关闭游客结账和评论注册设置，验证权限测试通过。
- [x] 9.3 验证已登录用户可正常结账与留言，未登录用户不会看到本地密码表单。

## 10. 部署与系统验证

- [x] 10.1 创建 systemd、Nginx 和部署脚本，验证服务仅监听 `127.0.0.1:8765`。
- [x] 10.2 在 Oracle 主机部署服务、插件、双语言页面和私有文章，验证健康检查与
  WP-CLI 状态。
- [x] 10.3 运行 `openspec validate add-astral-counsel-channel --strict`、Python
  测试、PHP 测试和 Playwright 测试，验证全部通过。
- [x] 10.4 验证真实站点匿名占卜、Google 登录、语言切换、来源参数、管理员入口、
  日志脱敏、移动端布局和回滚脚本，输出最终验证记录。

## Workflow follow-up

- 完成实现审查后执行 `$openspec-verify-change`。
- 通过验证后执行 `$openspec-archive-change` 并同步主规格。
