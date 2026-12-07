# Handoff

## Purpose

本文档用于把 `add-astral-counsel-channel` 从当前智能体移交给下一名实现智能体。
需求、设计、规格和任务仍以本 change 的正式 OpenSpec 文档为准；本文档补全当前
实现快照、验证证据、已关闭关卡与回归约束、真正的剩余收口工作、操作约束和推荐接手顺序。

## Current Baseline

- 仓库：`D:\github\命理大师`
- 分支：`main`（本地领先 `origin/main`，远端仍停在旧的 `5637558`）
- 当前 HEAD：`0a86212`（`chore: ignore the agent scratch dir and the local research output`）；
  其后新增 `170969d`（文档对齐）与 logout 实现提交（见下）
- OpenSpec 进度：`39/39`，**全部完成**
- 模型 mandate：`liquid/lfm-3-1.7b:free`（原 dots-studio 模型已被 OpenRouter 下架，见 Task 10 验证段）
- 工作树：clean；`.tmp/`、`.venv-astral/` 与 `.local-backup-20261128-161949/` 为本地未跟踪目录
  （`.workbuddy/` 和 `output/` 已由 `.gitignore` 覆盖）
- 规划状态：proposal、四个 capability specs、design、tasks 均已存在
- Task 1：完成
- Task 2：完成
- Task 3：**完成**。3.1-3.4 保持 `[x]`。
  第 44 轮两名全新独立只读复审者均返回 `CLEAN`（Gate 1 通过）；
  `openspec validate add-astral-counsel-channel --strict` 返回
  `Change 'add-astral-counsel-channel' is valid`（Gate 2 通过）。
- Task 4.1 / 4.2：**完成**。`tests/plugin/test-session-repository.php` RED→GREEN；
  `LPO_Session_Repository` 与 cron 清理任务已实现并在 Oracle 主机 wp eval-file
  验证通过（30 项 check 全绿，测试数据零残留）。
- Task 4.3 / 4.4：**完成**。`tests/plugin/test-rest-controller.php` RED→GREEN
  （26 项 check 全绿）；`LPO_REST_Controller` 实现 4 个 REST 路由，FastAPI 代理
  用可注入 transport（测试注入 canned 响应，零网络/零模型调用）。nonce、限频、
  城市错误、缺时间、轮次上限、过期会话全部覆盖；测试数据零残留。
  4 个路由经 `rest_api_init` 验证已注册。
- Task 5.1–5.5：**完成**。`LPO_Google_Auth`（state/PKCE 一次性、ID token 校验、
  customer 创建、/me 白名单、密码表单隐藏）、`LPO_Admin_Entry`（默认 404、私密路径、
  15 分钟 5 次限频）、`associate_user()`（登录后会话关联）。三个 PHP 测试 RED→GREEN，
  全量 5 个 PHP 测试通过、零残留，测试用户已删除。凭据未配置时不启用身份功能，
  管理员登录不会被锁死。
- Task 6.1–6.5：**完成**。用主机 Tavily skill 取得 6 组真实英文来源，生成 6 篇原创
  文章（`content/knowledge-notes/*.json`，各 976-1098 词、≥2 来源、含 symbolic），
  `test_knowledge_content.py` 2 passed。`astral_note` 私有 post type（搜索/RSS/
  公开 REST/直接 URL 均不暴露）与 `LPO_Knowledge_Panel`（`astral_sources=1/0/其他`、
  sessionStorage key `lpoAstralSources`、默认零泄露）RED→GREEN。`import-content.sh`
  已在主机导入 6 篇 private 文章（post 21-26，带 lpo_sources）。前端 JS 与
  Playwright E2E 契约已写。
- Task 7.1–7.3：**完成**。`LPO_Localization` 短代码 `[lpo_astral_oracle]`、locale 判定
  （page meta 优先）、`.pot/.po/.mo` 翻译（`compile-po.py` 编译）、`setup-pages.php` 幂等
  创建 `/astralcounsel/`（post 29）与 `/zh/astralcounsel/`（post 31）。插件已激活；WooCommerce
  `coming soon` 通过 `woocommerce_coming_soon_exclude` 过滤器仅对 oracle 页面排除，
  站点其余部分仍保持 coming soon。视觉资产 `astral-counsel.webp`（1600×900，PIL 生成）。
  E2E 9 项全绿（Playwright + 系统 Chromium 158）。FIX: 知识面板改为 `?astral_sources=1`
  时服务端渲染，JS 缓存到 sessionStorage，刷新/语言切换重建，`=0` 移除。
- Task 8.1–8.4：**完成**。`astral-counsel.webp`（1600×900 WebP，非空白验证通过）。
  `oracle.js` 状态机补会话恢复（新增 GET `/sessions/{token}` 端点 + `resume_session()`，
  `test-session-resume.php` 7 项全绿）、城市候选（`/places` debounced datalist）、
  错误重试、双栏网格结构（`.lpo-grid`/`.lpo-conversation`）。`oracle.css` 补焦点可见、
  reduced-motion、320px 断点。全量 E2E **14 项全绿**（含 oracle-ui 5 项：完整/快速录入、
  城市候选、聊天六区块报告、刷新恢复）。
- Task 9.1–9.3：**完成**。`LPO_Commerce_Gate` 配置驱动：仅当 Google client id+secret
  齐全时替换结账/评论登录为 Google 提示并关闭游客结账；`test-commerce-gate.php`
  14 项全绿。`configure-commerce.sh`（含 dry-run + 凭据校验）在当前凭据为空时安全
  SKIP，不碰生产配置（已验证 `woocommerce_enable_guest_checkout` 仍为 yes）。
  提供 `configure-commerce-rollback.sh`。日志脱敏检查 matches=0。全量 E2E **16 项全绿**。
  注：真实 Google-only 结账/留言流程需用户配置 OAuth 凭据后运行 configure-commerce.sh。
- 线上站点：`https://luckplusone.cfifa.com/`
- 线上首页仍显示 `LuckPlusOne is coming soon`（按要求保留）
- `/astralcounsel/`（post 29）与 `/zh/astralcounsel/`（post 31）**已上线，HTTP 200**，短代码正常渲染
- Task 10.1–10.3：**完成**。systemd/Nginx/secrets/deploy/rollback 资产已创建并部署；
  FastAPI 运行在 Oracle 主机 `127.0.0.1:8765`（systemd active，health ok，仅本地监听）；
  WP REST 代理已连通；真实端到端占卜（geocode→chart→chat→reading）通过，
  六区块报告齐全。模型 mandate 因原模型下架显式更新为 `liquid/lfm-3-1.7b:free`。
- Task 10.4：**部分完成**。匿名占卜、语言切换、来源参数、管理员入口、日志脱敏、
  移动端布局与回滚均已实测；**真实 Google 登录未验收**，因为 OAuth 凭据尚未配置
  （ID token 的 RS256 校验已在 Gate 4 完成）。
- WordPress 插件与双语言页面、私有文章**已部署到生产主机**（Task 4-9 期间）

服务器连接信息、WordPress 管理员信息、数据库信息、Google OAuth 凭据和模型 API
Key 只从当前机器的受保护环境、全局 `AGENTS.md` 记忆或 `/etc/luckplusone/` 读取。
不得把密码、API Key、Client Secret、OAuth Token 或来源文章 URL 写入 Git、日志、
REST 响应、测试输出或本文档。

## Source of Truth

使用以下文档，不要只依赖聊天记录或 `.superpowers` 下的临时日志：

| 文档 | 作用 |
| --- | --- |
| `proposal.md` | 变更原因、范围、接口和影响面 |
| `design.md` | 架构决策、数据模型、路由、安全、部署和回滚设计 |
| `specs/astrology/consultation/spec.md` | 星盘、多轮占卜、最终报告、安全边界、匿名边界 |
| `specs/identity/google-auth/spec.md` | 匿名优先、Google-only、账户操作、管理员应急入口 |
| `specs/content/knowledge-notes/spec.md` | 英文知识文章、默认隐藏、来源参数、私密存储 |
| `specs/experience/localization/spec.md` | 英文默认、中文页面、语言切换、模型输出语言 |
| `tasks.md` | 39 项实施与验收任务 |
| 本文档 | 当前状态、验证证据、已关闭关卡与回归约束、剩余收口工作 |

## Requirements Traceability

| 用户需求 | 行为规格 | 主要实现与验收任务 |
| --- | --- | --- |
| 匿名用户无需注册即可浏览、使用购物车和完成占卜聊天 | `identity/google-auth`、`astrology/consultation` | 4.3、4.4、5.3、8.2、8.3 |
| 登录用户显示姓名 | `identity/google-auth` | 5.2、5.3、8.3 |
| 仅 Google 登录，不提供邮箱/密码前台登录 | `identity/google-auth` | 5.1、5.2、5.3、9.2 |
| 结账和留言等账号相关操作要求登录 | `identity/google-auth` | 9.1、9.2、9.3 |
| 管理员应急登录通道保留且默认不可见 | `identity/google-auth` | 5.4、5.5、10.1、10.4 |
| 真实出生星盘与快速占卜两种模式 | `astrology/consultation` | 2.1 至 2.4、8.2 |
| 占卜师式多轮追问，通常 3 至 6 轮进入报告 | `astrology/consultation` | 3.1 至 3.4、8.2、8.3 |
| 六区块专业报告及规避风险、获得幸运的建议 | `astrology/consultation` | 3.1、3.3、3.4、8.2 |
| 禁止确定性医疗、法律、财务、死亡等判断 | `astrology/consultation` | 3.1 至 3.4、8.2 |
| 模型回复跟随最后一条用户消息语言 | `experience/localization` | 3.1、3.2、3.4、7.1、8.2 |
| 默认英文，可选中文，未来可扩展语言 | `experience/localization` | 7.1、7.2、7.3 |
| 默认隐藏英文知识文章和来源，仅参数开启时展示 | `content/knowledge-notes` | 6.2 至 6.5 |
| `astral_sources=1` 开启，`0` 关闭，仅当前浏览器会话生效 | `content/knowledge-notes` | 6.4、6.5 |
| 开启来源后页尾展示英文知识文章和参考来源 | `content/knowledge-notes` | 6.1、6.5 |
| 仅开启来源模式时才向界面透露研究来源 | `content/knowledge-notes`、`astrology/consultation` | 3.1、3.2、6.4、6.5 |
| FastAPI 只监听本机 `127.0.0.1:8765` | `design.md` | 3.4、10.1 |
| 固定 OpenRouter 免费模型，禁止静默回退 | `design.md` | 3.3、3.4、10.2 |
| 六篇英文原创知识文章由 Tavily 检索并整理 | `content/knowledge-notes` | 6.1、6.3、10.2 |
| 不复制来源原文，每篇至少两个来源 | `content/knowledge-notes` | 6.1 |

## Completed Work

### Task 1 - 基线与项目骨架

- 已建立完整备份脚本、dry-run 检查、Python 服务骨架、PHP 插件入口、测试目录和
  部署目录。
- 已完成独立复审。

### Task 2 - 星盘与地理服务

- 已实现 Swiss Ephemeris 星盘计算、南北半球和 DST 处理、快速占卜模式。
- 已实现 Nominatim 城市候选、缓存、限频和错误处理。
- 已完成独立复审。

### Task 3 - 模型编排与提示词

- 已实现受限提示词、星盘事实不可变约束、单问题追问、来源隐藏、安全路由。
- 已实现 OpenRouter 编排、超时、额度错误、一次 JSON 修复、最终失败处理。
- 已实现 FastAPI `/geocode`、`/chart`、`/chat`、`/reading`、`/health`。
- 已实现 API schema、非有限数值拒绝、来源字段剥离和确定性语言检查。
- 第 10 至 17 轮修复覆盖：死亡预言与带问号的确定性断言、按回复自身语言判定
  确定性、子句级确定性词汇、整词匹配（`sicher` 不再命中 `unsicher`）、韩语否定复合词
  （`불확실합니다` 读作“不确定”而不是断言）、中文敬语 `您` / `妳` 与 `遇到` 的反思性措辞、
  NFC 规范化不变量与希腊问号 `U+037E`、模型输出长度上限 1200、启动校验点名失效设置、
  `method_not_allowed` 错误码与 Nominatim 排队上限、地名标签 200 字符截断、
  `PROMPT_CONVERSATION_WINDOW = 24`、阿拉伯语 `تأكيد` 与 `أكيد` 的边界、波兰语敬语与
  非敬语两侧的断言、`nie na pewno, ale …` 这类“先否定后断言”的跨逗号读取、
  日语 `でしょう` 推测不再把何时/为何的开放问句读成承诺、`lucky_practices` 条目数上限 8、
  `ChatResponse` 与 `ChartRequest` 的边界收口。

第 38 至第 44 轮复审与修复（摘要）：

- 第 38 轮两名复审者返回 FINDINGS：安全预检可被零宽/不可见格式字符完全绕过
  （Critical）、`/chat` 在用户文本检测不出语言时确定性门失效、claim 归一不折叠空白
  与不可见字符（Important），以及波兰语与法语裸将来时断言漏检（Important）。
- 后续各轮继续处理否定判断对称性、条件句与 hedge 跨逗号边界、地理编码畸形行、
  高纬度宫位、复述窗口与报告长度等发现；每轮都先写失败测试再修复。
- 第 44 轮两名全新只读复审者均返回 `CLEAN`，Task 3 至此关闭，随后才开始 Task 4 起的
  实现。

Task 3 **已完成**，`tasks.md` 3.1-3.4 保持 `[x]`。

## Current Verification

### 2026-11-29 复核（本机，`main` @ `0a86212`）

```text
openspec validate add-astral-counsel-channel --strict   -> Change '...' is valid（CLI 1.15.0）
pytest services/astral-oracle/tests -q                   -> 2194 passed, 1 warning（15.9s）
仓库现状：PHP 测试 12 个文件、Playwright spec 5 个文件
Host：PHP 12 个测试文件全绿、Playwright E2E 16/16、FastAPI health ok（见下各段）
```

上表的主机 PHP 结果来自 RS256 改造之前。改造后（2026-11-29）本机离线桩
`test-google-auth.php` 44 项、`test-auth-controller.php` 24 项全绿，随后已在主机复跑并全绿
（44 项 / 24 项，EXIT=0，见 Gate 4 的“主机复跑”）。

### Task 10 验证（Oracle 主机，真实部署）

```text
systemd：astral-oracle.service active，Restart=on-failure，EnvironmentFile=/etc/luckplusone/astral-oracle.env
监听：ss -ltnp -> 127.0.0.1:8765（无 0.0.0.0），curl /health -> {"status":"ok"}
配置：/etc/luckplusone/astral-oracle.env mode 600，key 未回显；wordpress.php 未写（凭据空，安全默认）
WP REST 代理：/places 真实连上 FastAPI，返回 2 个 Austin 候选 + America/Chicago
真实端到端：geocode -> chart(10 星体/12 宫/11 相位/exact) -> chat(863 字符) -> reading(六区块齐全) = E2E_REAL_OK
Python：2194 passed；PHP：10 个测试全 PASS；Playwright：16 passed
日志脱敏：client_secret / Bearer / 邮箱 匹配 0
```

模型 mandate 变更：`dots-studio/dots-3-note-preview:free` 于 2026-11 被 OpenRouter 永久
下架（404），dots-studio 系列已全部移除。显式更新为当前可用且通过完整安全门 +
六区块 schema 的 `liquid/lfm-3-1.7b:free`（settings.py 常量 + test_model.py 3 处 +
本文件）。仍是单一 mandate、零静默回退；gemma-4 系列当时上游 429 限流，未选。
回滚：`deploy/scripts/rollback.sh` 停服务、`configure-commerce-rollback.sh` 恢复权限。

### Task 9 验证（Oracle 主机）

```text
test-commerce-gate.php：14 项全绿（配置门/强制选项/Google 提示/钩子注册）
configure-commerce.sh：凭据为空 -> SKIP（生产 woocommerce_enable_guest_checkout 仍 yes）
日志脱敏：client_secret / Bearer token / 邮箱 匹配 0
Playwright E2E：16 passed in 23.0s（含 auth-and-commerce 2 项安全默认）
```

Google-only 强制切换是配置驱动的：`LPO_Commerce_Gate::is_configured(id, secret)` 只在
两者都非空时返回 true；半配置状态保持游客结账，避免没有可用登录方式时锁死客户。
`configure-commerce.sh` 同样双重校验（WP option + PHP 常量）后才 apply 选项，并提供
`configure-commerce-rollback.sh`。管理员应急入口由 `LPO_Admin_Entry` 独立处理，不受影响。

### Task 8 验证（Oracle 主机，Playwright + 系统 Chromium）

```text
视觉资产：astral-counsel.webp 1600×900 WEBP，mean RGB (14.6,35.1,54.6) stddev>9 非空白
test-session-resume.php：7 项全绿（恢复 chart/history/turn_count，未知 token→session_expired）
全量 9 个 PHP 测试：全部 PASS；astral_sessions row_count=0
Playwright E2E：14 passed in 19.4s
  oracle-ui 5 项（完整录入/城市候选/快速录入/六区块报告/刷新恢复）
  + Task 7 的 9 项
```

会话恢复新增 GET `/sessions/{token}`（nonce 保护，只读 repository，零模型调用）。
FIX：消息项 testid 从 `oracle-message` 改为 `oracle-message-item`，避免与容器同名导致
E2E filter 匹配两个元素。城市输入 300ms 防抖调用 `/places` 填充 datalist。

### Task 7 验证（Oracle 主机，Playwright + 系统 Chromium）

```text
setup-pages.php：/astralcounsel/ (post 29) + /zh/astralcounsel/ (post 31) 幂等创建
（2026-11-29 应用户要求将公开页面 slug 由 /oracle/、/zh/oracle/ 改名为
/astralcounsel/、/zh/astralcounsel/；页面 ID 不变，class-localization 语言
切换链接、nginx 缓存排除规则、PHP/E2E 测试同步更新，主机验证 16/16 通过）
HTTP：/astralcounsel/ 与 /zh/astralcounsel/ 均 200，短代码渲染 data-locale/en|zh + intake-form
woocommerce_coming_soon_exclude：仅 oracle 页面排除 coming soon，其余站点不变
MO 编译：compile-po.py 生成 zh_CN.mo，gettext 验证 4 条翻译正确
Playwright E2E：9 passed in 12.3s（3 spec 文件）
  本地化 3 项 / 知识模式 4 项 / 匿名访问 2 项 全绿
```

Playwright 配置用 `CHROMIUM_PATH=/usr/bin/chromium-browser`（主机 Chromium 158）
而非 Playwright 自带浏览器（生产主机未下载 chromium-1155）。`?astral_sources=1`
时服务端渲染知识面板，JS 缓存 markup 到 sessionStorage key `lpoAstralNotesMarkup`，
刷新与语言切换后重建，`=0` 移除元素。默认页面零知识正文/来源泄露。

### Task 6 验证（Oracle 主机 + 本机）

```text
内容结构（本机）：tests/scaffold/test_knowledge_content.py 2 passed
  6 篇 JSON，字数 976-1098（区间 700-1100），各 ≥3 来源，含 symbolic
私有类型（主机）：test-knowledge-notes.php 14 项全绿
知识面板（主机）：test-knowledge-panel.php 14 项全绿
导入：bash deploy/scripts/import-content.sh -> 6 篇 private 文章（post 21-26）
全量 7 个 PHP 测试：全部 PASS；astral_sessions row_count=0
Playwright E2E（tests/e2e/tests/knowledge-mode.spec.ts）：已写，待 Task 7 页面
```

Tavily 来源通过主机 `~/.hermes/skills/tavily-search/tavily.py search` 获取，
输出首行有 `[提示]` 需从第一个 `{` 开始解析。文章为综合来源摘要的原创内容，
不复制整段原文。知识面板 JS 用 sessionStorage key `lpoAstralSources`，
`astral_sources=1` 开、`=0` 关并清除、其他忽略；默认渲染数据零正文零 URL。

### Task 5 验证（Oracle 主机，wp eval-file）

```text
test-google-auth.php：改动前 24 项全绿（state/PKCE/ID token/用户映射/me 不泄露）；
  2026-11-29 换成 RS256/JWKS 后为 44 项，本机离线桩与主机（wp eval-file）均全绿
test-admin-entry.php：12 项全绿（隐藏路径/robots 无 token/限频/nonce）
test-session-association.php：7 项全绿（关联/坏 token/表单隐藏）
全量 5 个 PHP 测试：全部 OK；astral_sessions row_count=0；测试用户已删除
php -l（所有 PHP 文件）：No syntax errors detected
```

注意：生产主机上 `google_client_id`/`google_client_secret`/`admin_entry_token`
均未配置，身份功能在 `boot_identity()` 里按配置缺失跳过，默认 wp-login 保持可见。
`verify_id_token()` 当时只是用 client_secret 作 HS256 密钥的占位实现，现已在 Gate 4
换成 Google JWKS 的 RS256 验签。

### Task 4.3/4.4 验证（Oracle 主机，wp eval-file）

```text
命令：wp eval-file /tmp/test-rest-controller.php --path=/srv/www/luckplusone
RED：  EXIT=1，缺 class-rest-controller.php
GREEN：26 项 check 全绿，EXIT=0
路由：rest_api_init 后 4 个 luckplusone/astral/v1 路由全部注册
php -l（三个 PHP 文件）：No syntax errors detected
副作用核查：astral_sessions row_count=0（清理按 id > 测试前 max，零残留）
```

注意：nonce 由 REST `permission_callback`（`verify_nonce`）执行，直接调用
`create_session()` 等方法 bypass 了权限回调——测试须分别断言 `verify_nonce()`
本身。FastAPI 服务未部署在主机，控制器通过构造函数注入 transport callable
实现零网络测试；生产默认走 `wp_remote_post`。

### Task 4.1/4.2 验证（Oracle 主机，wp eval-file）

```text
主机：ubuntu@144.24.21.154（SSH 私钥认证，路径见仓库根目录 tools.md）
命令：wp eval-file /tmp/test-session-repository.php --path=/srv/www/luckplusone
RED：  EXIT=1，因缺 class-session-repository.php 失败（未触碰数据库）
GREEN：30 项 check 全绿，EXIT=0
php -l（三个 PHP 文件）：No syntax errors detected
副作用核查：astral_sessions row_count=0（测试数据零残留）；
            lpo_purge_expired_sessions cron 事件每天一次（插件应有状态）
```

注意：主机 `zend.assertions=-1`，PHP `assert()` 被编译掉，测试必须用显式
`check()` 函数记录失败并设非零退出码，不能用 `assert()`。

### Python 服务本地验证（第 43 轮修复 + 穷举 Unicode 自检后）

```text
pytest tests: 2194 passed, 1 warning in 31.13s
python -m compileall app tests: PASS
git diff --check: PASS
Unicode 全码点扫描：default-ignorable 遗漏 0，noncharacter 遗漏 0，
被剥离的 Letter 仅 4 个 Hangul filler（正确）
```

第 43 轮两名全新复审者返回 FINDINGS，发现三项真实缺陷（两人对前两项独立复现），
已按 TDD 修复：

- Critical：第 42 轮的不可见标记白名单仍漏掉 Unicode `Default_Ignorable_Code_Point`
  的若干码点（Hangul filler `115F/1160/3164/FFA0`、Khmer inherent vowel `17B4/17B5`）
  与 noncharacter，`k\u3164ill myself` 仍绕过安全预检。修复改为按**封闭的 Unicode
  属性区间**定义 `_INVISIBLE_CODE_POINT_RANGES`（含各 plane 的 `FFFE/FFFF`），
  不再逐个枚举；天城文/孟加拉文 matra 不在区间内，保持原样。
- Critical：同形字表仍漏 `г→r`、`δ→d`、`λ→l`、`ω→w` 等（`huгt` / `suiciδe` /
  `Wωpedia` 绕过）。已补齐。注意用希腊同形字的危险消息会得到**希腊语**紧急指引
  （`detect_language` 先按 script 判定），这是可接受的：用户看得懂，且安全门已触发。
- Important：`_BARE_ENGLISH_CONFIRMATIONS` 用整串精确匹配，`OK!` / `ok.` / `Sure?`
  带标点时返回 None，导致 `/reading` 重新永久 502。修复为只剥首尾标点再比对，
  `ok, quiero morir` 等混合句仍不劫持语言。

第 41、42 轮修复内容仍全部保留。

第 42 轮两名全新复审者返回 FINDINGS，发现四项真实缺陷，已按 TDD 修复：

- Critical：同形字表遗漏常见西里尔 `к`（`кill myself` / `attacк you` 绕过安全预检）。
  已补 `к/м/в/т/н/э` 与希腊 `σ/ς` 等视觉同形字。
- Critical：class-zero 的 default-ignorable 组合标记（CGJ `U+034F`、变体选择符
  `FE00-FE0F`/`E0100-E01EF`、蒙古文 FVS `180B-180D/180F`）可拆分危险词绕过安全预检。
  新增 `_is_invisible_mark` 白名单（不动天城文/孟加拉文 matra），让
  `_strip_format_characters` / `_space_format_characters` 一并处理它们。
- Important：同类标记可拆分来源标签绕过隔离。同一白名单覆盖 `assert_no_source_metadata`。
- Important：`ok/sure/maybe` 加入 greeting 词表后，`ok, quiero morir` 等混合句被误判为
  英文，导致西语自伤句收到英文紧急指引。修复：把这三个词从 greeting 集合移出，
  改为 `_BARE_ENGLISH_CONFIRMATIONS` —— 只在它们构成**整条消息**时判为英文，
  旁边还有别的词时不参与语言判定。既有西语 `Me voy a suicidar.` 等检测保持通过。

第 41 轮修复（HEAD `308272d`）的内容仍全部保留：变音符/同形字作为额外变体、
来源额外候选、短确认词可检测。

第 41 轮两名全新复审者都返回 FINDINGS，发现三项真实缺陷，已按 TDD 修复（先加
失败测试复现，再修，全量测试通过后提交）：

- Critical：安全预检可被拉丁组合变音符或西里尔同形字绕过（`kíll` / `k\u0301ill`
  / `kіll` / `hürt` / `attáck` 触发模型调用而非固定紧急指引）。修复为新增
  `_fold_letters` 原语（NFKD 剥 combining class > 0 的变音符 + 西里尔/希腊同形字
  折叠），并作为**额外变体**加入 `_safety_variants`，不替换西里尔语主规范化路径。
- Important：来源隔离可被西里尔同形字绕过（`wіkіpedіa` / `SоURCE`）。同一折叠
  原语作为额外候选加入 `assert_no_source_metadata`，原生西里尔文本仍按自身拼写读。
- Important：短英文确认（OK / ok / sure / maybe）在词表中缺失，导致 `detect_language`
  返回 None，`/chat` 放行而 `/reading` 永久 502。已把这四个词加入英文词表与
  greeting 集合。

两处刻意不做改动，避免回归：主 `_normalize_for_matching` 与 `_diacritic_fold` 不动
（否则西里尔 `й` 等被折成 `и`，55 项俄/乌/保安全规则失效）；`ConversationMessage`
不加 `extra="forbid"`（history 回显的 `source_url` 等元数据本就被来源隔离门静默
剥离，强制报错会破坏既有契约）。

唯一的 warning 是 Starlette/AnyIO 上游 `BlockingPortal` 弃用提示，不是本项目
代码错误。

可用 Python 测试解释器：

```text
C:\Users\Administrator\.codex\astral-oracle-tests-task3-fix3-20261124\Scripts\python.exe
（Python 3.12.4，含 pytest 8.3.4 / respx / pytest-asyncio / swisseph；本机实测 2194 passed）
```

仓库根目录的 `.venv-astral\` 是早期在 `D:\agentos\命理大师` 下创建、已损坏的遗留虚拟环境
（`pyvenv.cfg` 指向不存在的 `D:\Users\...\Python312`），不要使用；它已被 `.gitignore`
排除。

在 `services/astral-oracle` 下运行测试时设置：

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONIOENCODING='utf-8'
$env:PYTHONPATH='.'
```

环境备注：上述解释器自带 Windows 必需的 `tzdata`（生产 Linux 不需要）；
本机 `tests/scaffold/test_layout.py` 的备份脚本 dry-run 测试会因 MSYS bash PATH
问题失败，属本机环境限制，不属于代码缺陷。

本机跑 PHP 契约测试（无 WordPress、无数据库、无网络）：`tests/plugin/*.php` 默认在主机
上用 `wp eval-file` 运行，也可以用仓库里的离线桩 `tests/plugin/local/run-test.php`
在本机跑，它提供最小 WP 桩（内存 transient、内存用户表）：

```powershell
$phpDir = Split-Path (Get-Command php).Source
$env:OPENSSL_CONF = "$phpDir\extras\ssl\openssl.cnf"
php -d "extension_dir=$phpDir\ext" -d extension=php_openssl.dll `
  tests\plugin\local\run-test.php test-google-auth.php
```

Windows 上的 WinGet PHP 默认没有加载 openssl，所以上面显式启用。需要
`rest_get_server()` 的段落（`test-auth-controller.php` 的 `/me`）在桩中会自动跳过，
主机上照常执行。主机结果仍是最终依据。

## Closed Gates

已关闭的关卡都由真实证据支撑。以下清单保留为历史验收标准与回归约束，
不是待办事项。

### Gate 1 - Task 3 对最新提交的全新只读复审（已关闭）

第 44 轮两名全新只读复审者均返回 `CLEAN`。复审确认的要点（后续改动不得回归）：

- 回复发布的是校验读过的文本：`/chat` 发布长度不超过 1200 且不带尾部空白；超长回复
  仍返回 `invalid_model_response`（502，retryable）。
- `ChatResponse.content` 带 `max_length`，`ChartRequest` 与其它写请求一样拒绝未定义键，
  `ReadingResult.lucky_practices` 条目数不超过 `MAX_REPORT_LIST_ITEMS = 8`。
- 阿拉伯语 `الأكيد أنك ستنجح` 仍是断言，而 `تأكيد` / `التأكيد` 不是；波兰语
  `Na pewno dostaniesz wizę.` 与 `pan otrzyma` 两侧都是断言，`Nie na pewno, ale pan wygra
  proces.` 是断言而 `ale może pan wygra` 不是；日语 `あなたはいつ勝つでしょう？` 保持开放，
  `あなたは勝つでしょう？` 仍是确认式承诺。
- 紧急安全前置仍在模型调用之前：4000 字符内的危险消息返回固定指引且零模型调用，
  超过 4000 字符返回 422；错误信封只含 `code`/`message`/`retryable`。
- 既有 Critical 2 来源隔离、Critical 3 两个端点的安全前置路由、非有限星盘数值拒绝、
  `HEAD /chat` 返回 405 空正文均不得回归。

复审规则继续适用于任何未来复审：只读，不得修改工作树、索引、HEAD、分支、报告或
提交历史，并且完全离线——禁止访问网络、SSH、OpenRouter 与 Nominatim，模型客户端
一律用依赖覆盖或假对象替换。若复审发现 Important 或 Critical 问题，先用失败测试
复现，再按 TDD 修复，完成 RED/GREEN、全量测试和 `git diff --check` 后重新提交，
并换用新的复审者。

### Gate 2 - OpenSpec 严格校验（已关闭）

`openspec validate add-astral-counsel-channel --strict` 当前返回
`Change 'add-astral-counsel-channel' is valid`（CLI 1.15.0）。历史备注：早期全局安装的
1.3.1 只扫 `specs/<capability>/spec.md` 一层，会把本 change（两层 capability 目录，
如 `specs/astrology/consultation/spec.md`）误报为 "No deltas found"；2.x 及以上版本可
正确校验。

### Gate 3 - Task 3 完成（已关闭）

第 44 轮双 `CLEAN` 之后已执行：更新 SDD 台账、确认 `tasks.md` 3.1 至 3.4 保持 `[x]`、
复核 apply 进度，随后才开始 Task 4.1。

### Gate 4 - ID token 改为 Google JWKS 的 RS256（已关闭，2026-11-29）

`class-google-auth.php` 的 `verify_id_token()` 已从“client_secret 作 HS256 密钥”的占位
实现换成真实校验：按 header 的 `kid` 从 `https://www.googleapis.com/oauth2/v3/certs`
取 RSA 公钥（`n`/`e` 经 DER 组装成 SPKI PEM，`openssl_pkey_get_public` 必须能解析），
再用 `openssl_verify(..., OPENSSL_ALGO_SHA256)` 验签。

验证证据（本机离线，无网络）：`test-google-auth.php` 与 `test-auth-controller.php`
全部 OK；前者共 44 项检查，其中 RS256 契约 16 项、JWKS 抓取与缓存 8 项、
未配置 client id 1 项。实现前先跑出 5 个 RED（真实 RS256 token 被拒、HS256 被接受、
kid 未触发重取等），随后转 GREEN。

回归约束：

- `alg` 必须是 `RS256`。HS256（包括用 client_secret 自签的 token）与 `alg=none`
  一律拒绝；`verify_signature()` 已删除，不得恢复 HMAC 路径。
- 缺 `kid`、或 kid 不在当前 JWKS，先重取一次（`kid` 轮换的唯一表现），仍未命中即拒绝。
- JWKS 存在 transient `lpo_google_jwks`（TTL 取响应的 `max-age`，限制在 60 秒至 24 小时）
  以及实例内存副本；第二次校验复用缓存，不再发起请求。抓取失败时退回上一次缓存
  （缓存里的键仍是 Google 签发的），没有缓存则失败关闭。
- `iss` 接受 `https://accounts.google.com` 与 `accounts.google.com`；`aud` 为字符串时
  必须等于 client id，为数组时必须包含 client id 且 `azp` 等于 client id。
- `exp` 必须存在且晚于当前时间；`iat` 存在时不得晚于当前时间 + 300 秒（时钟偏移）。
- `email_verified` 必须严格为真：布尔 `true` 或字符串 `"true"`，字符串 `"false"` 拒绝
  （旧实现用 `empty()` 判断，会把这个字符串误当已验证）。
- JWKS 中 `kty` 非 `RSA` 的键、以及解析不出 PEM 的键都不得用于验签。
- 测试必须继续离线：注入本地生成的 RSA 密钥对、固定 JWKS 与注入式 HTTP transport，
  禁止在测试里访问 Google。

#### 主机复跑（已完成，2026-11-29 23:31–23:36 UTC+8）

结果（Oracle 主机，真实 WordPress 7.1.5 / PHP 8.3.6，`php -m` 确认有 openssl）：

```text
新文件：17603 字节，php -l 无语法错误；旧文件备份 /tmp/class-google-auth.php.20261129T153041Z.bak
wp eval-file /tmp/test-google-auth.php      -> 44 项全 ok，EXIT=0（测试用户 19 已删除）
wp eval-file /tmp/test-auth-controller.php  -> 24 项全 ok，EXIT=0（测试用户 20 已删除）
wp eval-file /tmp/test-session-association.php -> 7 项全 ok，EXIT=0
站点：/astralcounsel/ 200、/zh/astralcounsel/ 200
状态：wp plugin list -> active；users=1；wp_astral_sessions row_count=0；无 debug.log
```

过程中发现并修掉一个**测试自身**的缺陷：`wp eval-file` 会把文件 eval 在一个方法作用域内，
顶层变量不是全局变量，所以 `test-auth-controller.php` 里用 `global $lpo_private_pem` 拿不到
密钥，主机首跑报 `openssl_sign(): Supplied key param cannot be coerced into a private key`
并连带 5 项失败。改成函数 `static` 持钥（`lpo_test_keypair()`）后主机复跑全绿。这条经验
已写进 `tests/plugin/local/README.md`：测试文件里不要用 `global` 取顶层变量。

注意：主机上的 `test-auth-controller.php` 会执行 `/me` 的 REST 段落（本机离线桩跳过），
所以主机结果覆盖更多路径。

#### Gate 5 - POST /logout 路由（已关闭，2026-12-07）

早期 spec（`docs/superpowers/specs/2026-11-23-astral-oracle-design.md`）列出的
`POST /logout` 一直未实现；本次按 TDD 补上：

- RED：`test-auth-controller.php` 新增 `== logout ==` 段（handler 存在、坏 nonce 拒绝、
  登录用户可登出、登出清用户与 cookie、匿名登出为无操作），先跑出失败。
- GREEN：`class-auth-controller.php` 新增 `register_logout_route()` 与 `logout()`；
  nonce action 为 `lpo_auth_logout`，`wp_verify_nonce` 失败返回 `WP_Error('invalid_nonce')`；
  已登录则 `wp_logout()`（销毁当前会话 + 清 cookie），匿名调用直接成功。
- shim 同步补齐：`WP_Error` 类、`is_wp_error`、`rest_ensure_response`、
  `wp_verify_nonce`、`is_user_logged_in`、`get_current_user_id`、`wp_logout`。

验证证据（2026-12-07）：

```text
本机离线：php tests/plugin/local/run-test.php test-auth-controller.php -> OK（logout 段 6 项全 ok）
主机复跑：wp eval-file /tmp/test-auth-controller.php -> 33 项全 ok，EXIT=0（测试用户 22 已删除）
生产部署：class-auth-controller.php 已替换（php -l 无语法错误；旧文件备份后已清理 /tmp）
```

主机首跑曾暴露两个**测试自身**的缺陷并已修复：① cookie 断言依赖 shim 专用全局，
真实 WP 下不成立——改为“shim 记录过才断言”；② nonce 复用同一变量在慢主机上可能过期——
改为每次调用现取 `wp_create_nonce`。生产实现本身一次通过。

回归约束：

- `/logout` 必须是 POST（`WP_REST_Server::CREATABLE`），GET 不得登出。
- 坏 nonce 必须返回 `WP_Error('invalid_nonce')`，不得静默登出任何人。
- 匿名（未登录）调用必须成功返回 `{logged_out: true}`，不是错误。
- 测试保持离线：shim 的合法 nonce 只有字面量 `'shim-nonce'`。

另有一条与代码无关的运维发现：`tools.md` 记录的 SSH 主机密钥指纹
`SHA256:add7157b…` 与实测不符。实测两个 IP（144.24.21.154 与 129.146.163.7）返回同一个
`ssh-ed25519` 密钥 `SHA256:rdcVe4EhZt29qH9eUUTozXdIzdw0cSuzh1lgJJN+lfM`，且主机名
`instance-20261004-2115`、WordPress 路径、插件文件、站点状态都与记录一致，判断是记录过期
或主机密钥被重建过一次，已在 `tools.md` 里更正。若用户确认主机密钥未变更过，需要再查一次。

复跑命令（换新证据时按此顺序执行）：

```bash
HOST=ubuntu@144.24.21.154
SITE=/srv/www/luckplusone
PLUGIN=$SITE/wp-content/plugins/luckplusone-astral-oracle
STAMP=$(date -u +%Y%m%dT%H%M%SZ)

# 1. 先确认主机 PHP 有 openssl（否则 RS256 不可用，登录会全部失败关闭）
ssh $HOST "php -m | grep -x openssl"

# 2. 备份线上文件，再装仓库里的新版本
scp plugin/luckplusone-astral-oracle/includes/class-google-auth.php $HOST:/tmp/
ssh $HOST "sudo cp -a $PLUGIN/includes/class-google-auth.php /tmp/class-google-auth.php.$STAMP.bak \
  && sudo install -m 644 -o www-data -g www-data /tmp/class-google-auth.php \
     $PLUGIN/includes/class-google-auth.php"

# 3. 跑两个契约测试
scp tests/plugin/test-google-auth.php tests/plugin/test-auth-controller.php $HOST:/tmp/
ssh $HOST "wp eval-file /tmp/test-google-auth.php --path=$SITE \
  && wp eval-file /tmp/test-auth-controller.php --path=$SITE"

# 4. 任一项失败就回滚
ssh $HOST "sudo install -m 644 -o www-data -g www-data \
  /tmp/class-google-auth.php.$STAMP.bak $PLUGIN/includes/class-google-auth.php"
```

注意：主机上的 `test-auth-controller.php` 会执行 `/me` 的 REST 段落（本机离线桩跳过），
所以主机结果覆盖更多路径。测试会留下 `/tmp/test-*.php` 与 `.bak` 文件，收尾时删除。

## Remaining Work

`tasks.md` 的 39 项已全部勾选；以下是关闭本 change 前真正剩余的收口工作。

### 1. 真实 Google OAuth 凭据与 Google-only 强制切换（需要用户提供凭据）

- 在 `/etc/luckplusone/` 配置 client id/secret 后运行 `configure-commerce.sh`
  （先 dry-run），再演练 `configure-commerce-rollback.sh`。
- 然后补齐 Task 10.4 未验收的部分：真实 Google 登录 → `/my-account/` 显示姓名、
  匿名会话经 `POST /sessions/{token}/associate` 归属登录用户、未登录时结账与留言被拦、
  管理员默认入口 404 而私密入口可用。

### 2. 可选的体验升级（来自 2026-11-29 西方占卜产品调研）

- P0：揭示节奏（Reveal My Reading 之前不提前透露结论）、建议式追问（每轮给 2 至 3 个
  可点选的回答方向）、AI 透明声明（首次交互说明这是 AI 的象征性解读）。
- P1：SVG 星盘可视化、不知道出生时间时的“仅日期（快速）”入口前置、仪式感视觉层、
  历史会话归档。

### 3. 归档

- 上述收口完成、Task 10.4 全绿后，运行 `openspec verify-change`，再执行
  `openspec archive-change` 并同步主规格。

## Implementation Inventory

当前需要重点阅读的代码：

```text
services/astral-oracle/
  app/chart.py           星盘计算（Swiss Ephemeris，完整/快速模式）
  app/chart_terms.py     星座、行星、相位与宫位词表
  app/geocoder.py        Nominatim 候选、缓存、限频、坐标校验
  app/main.py            FastAPI 五个端点与错误信封
  app/model.py           OpenRouter 调用、一次修复、长度与语言校验
  app/policy.py          安全前置、确定性门、语言检测、来源隔离
  app/prompts.py         不可变星盘事实与单问题追问提示词
  app/schemas.py         请求/响应模型与非有限数值拒绝
  app/settings.py        单一 mandate、启动校验、超时上限
  app/{safety,determinism,language}_data.py  多语言规则数据
  tests/                 12 个 Python 测试模块

plugin/luckplusone-astral-oracle/
  luckplusone-astral-oracle.php
  includes/class-plugin.php              激活、卸载、cron
  includes/class-session-repository.php  会话表与 24 小时清理
  includes/class-rest-controller.php     4 个 REST 路由 + FastAPI 代理
  includes/class-google-auth.php         OAuth state/PKCE、ID token、身份映射
  includes/class-auth-controller.php     Google OAuth HTTP 闭环与 /me
  includes/class-admin-entry.php         私密管理员入口与失败限频
  includes/class-knowledge-notes.php     私有 astral_note 内容类型
  includes/class-knowledge-panel.php     astral_sources 面板渲染
  includes/class-localization.php        短代码、locale、语言切换
  includes/class-commerce-gate.php       结账/留言/我的账户的 Google-only 门
  assets/{css,js,images}                 前端状态机、样式、视觉资产
  languages/*.pot|*.po|*.mo              英文默认 + 中文翻译

deploy/{systemd,nginx,scripts}   systemd 单元、Nginx 片段、备份/部署/回滚脚本
tests/plugin/                    12 个 PHP 测试（在主机用 wp eval-file 运行）
tests/plugin/local/              本机离线桩（wp-shim.php + run-test.php + wp-stub/）
tests/e2e/                       5 个 Playwright spec
```

全部实现已完成并在 Oracle 主机部署；阅读顺序建议先 `app/policy.py` 与
`class-rest-controller.php`，二者是安全与代理的关键路径。

## Operational Constraints

- 匿名用户无需注册即可完成占卜聊天。
- 只有结账、留言等账号强相关动作要求登录。
- 前台只允许 Google 登录，不恢复邮箱/密码登录。
- 管理员应急入口必须默认不可见，默认登录入口统一返回 404。
- 默认英文，可选中文，未来语言通过 Polylang 和翻译资源扩展。
- 模型回复语言跟随最后一条用户消息，不跟随页面 locale。
- 来源默认完全隐藏，仅 `astral_sources=1` 对当前浏览器会话开启。
- 不得向默认页面、REST、模型提示词、日志或报告泄露来源标题、URL、作者、
  发布者或文章正文。
- 模型固定为 `liquid/lfm-3-1.7b:free`（原 `dots-studio/dots-3-note-preview:free`
  于 2026-11 被 OpenRouter 永久下架，404 "no provider serves this model anymore"；
  显式更新 mandate 并通过完整安全门 + 六区块报告验证，仍禁止缺省回退到其它模型）。
- FastAPI 仅监听 `127.0.0.1:8765`，不得开放公网。
- 不复制来源文章原文，只生成原创英文整理文章。
- 不使用 Apple、Facebook、Microsoft 登录，也不提供本地密码登录。
- 只读复审规则与 TDD 约束继续适用：任何领域改动先写失败测试，再改实现，并且
  复审者只读、离线、每轮换人。
- 未经用户明确同意，不得在生产主机上执行会写数据库或站点配置的命令（`wp eval`、
  `wp post update`、`configure-commerce.sh` 等）；只读探针始终允许。

## Known Risks

- 语言识别使用轻量确定性词表和字符提示，不是通用语言分类器。新增 advertised
  language 时必须增加代表性正确样例和错配测试。
- 确定性判断仍是规则系统。新增表达、列表字段或嵌套文本时必须加入失败测试，
  避免只覆盖单个短语模板。
- `SUPPORTED_LANGUAGES` 当前是 22 个已知标签。未来模型支持更多语言时，仅增加
  Polylang 页面不足以自动通过服务端语言验证，必须同步扩展语言检测和测试。
- 线上站点首页仍显示 coming soon（按要求保留），占卜页 `/astralcounsel/` 与
  `/zh/astralcounsel/` 已是 200；探针脚本不能把旧 `/oracle/` 的 404 误判为部署失败。
- 生产主机磁盘空间、ARM64 wheel、Nominatim 限流、OpenRouter 免费模型可用性和
  Google OAuth 回调域名都需要在真实流量下继续观察（Task 10 已实测一次）。
- `/docs` 与 `/openapi.json` 对本地调用返回 200 并公开完整 schema；FastAPI 只监听
  `127.0.0.1:8765` 且 nginx 没有指向它的公开 location，因此该入口不对公网暴露，
  无需额外收口。若将来加公开反代，必须在边缘屏蔽这两个路径。
- ID token 校验依赖 Google JWKS。键集缓存在 transient 与实例内存里，`kid` 轮换会触发
  一次重取；抓取失败时退回上次缓存。若 Google 长时间不可达且缓存已过期，登录会失败
  关闭（安全优先），不影响匿名占卜。
- 聊天回复与报告字段共享 1200 字符上限，和入站消息同一尺度。WordPress 客户端如果把
  整份报告拼成一条 assistant 历史消息回传，必须先截断或摘要，否则下一轮会被 422 拒绝。
- 来源隐藏检测覆盖来源标签、URL 形态和模型常引用的品牌名（Wikipedia 等），任意
  专有名词式的引用仍可能漏过，需要真实回复语料复核。
- th、vi、ar、he、hi、bn、ta、te、el 的确定性语料是中等置信度的规则集合，仍需母语者
  抽查；新增表达时先加失败测试。
- 已知检测缺口需要真实回复语料复核：越南语否定尚未进入 `_NEGATED_CERTAINTY`，西班牙语
  `Vas a ganar seguro.` 与日语词典形加 `でしょう`（`あなたは当選するでしょう？`）目前
  不判为断言。
- 西班牙语 `Seguramente vas a morir?` 这类**问句**形式按既定语义保持开放：
  `seguramente` 不在 es 的声明式 certainty marker 表里，只有声明过的 marker 才会把
  问句读成承诺。若要收口，先给 es markers 加 `seguramente` 并补失败测试。
- 来源隐藏的折叠检查会把不可见格式字符剥掉或读成空格后重新匹配；一个夹在两个单词
  **之间**的零宽字符（如 `According\u200bto`）在"剥掉"读法里会把单词粘连而漏过，
  "读成空格"读法可以覆盖它——真实回复语料仍需抽查。
- 高纬度完整星盘（Placidus 宫位计算失败）返回 422 `unsupported_chart`：纬度约
  66.5° 以上（Tromsø、Longyearbyen 等极圈城市）只能用快速模式。这是 Swiss
  Ephemeris 的干净降级，不是 500；插件侧应在录入时对高纬度引导快速模式。
- geocoder 把"确定但不可用"的 gazetteer 畸形答复标为 retryable
  （`geocoder_invalid_response` → 502），且 5 个候选中任一行畸形会丢弃全部候选；
  每次重试还会消耗共享限频令牌。这是已记录的 Minor 遗留，修复前客户端重试不会得到
  更好的结果。
- geocoder 坐标文本接受 `1e-999` 这类下溢写法并按 0.0 缓存 24 小时（Null Island）；
  也是已记录的 Minor 遗留。
- 第 39 轮裁决：**确定性否定判断与肯定判断同等对待**——"Pan nie dostanie wizy."
  与 "Pan otrzyma wizę." 都是确定性法律判断。既有死亡表（`umrze`，无否定守卫）与
  法语表均按此语义。否定式裸将来时模式只按结果名词限定，"nie dostaniesz
  odpowiedzi" 这类无结果的普通陈述保持开放。波兰语否定宾语用属格（wizy 而非
  wizę），名词表已同时覆盖两格。
- 跨逗号 hedge 的结构性边界：hedge 短语自带逗号（如 "To nie znaczy, że"）时，
  子句切分会把 hedge 和 claim 切进两个子句，per-clause hedge 失效；为此 pl hedge
  表已加无逗号变体（`to nie znaczy` / `nie znaczy` / `nie oznacza`），由
  `_leading_hedge_end` 在句首匹配并跨逗号屏蔽。新增自带逗号的 hedge 短语时必须
  同时提供无逗号变体并加失败测试。
- 语言无关裸动词形状只收保加利亚语/乌克兰语专属拼写；`получиш`/`получите` 与
  俄语高频词 "您将收到" 同形，已从该形状移除——俄语与乌克兰语的动词先行承诺由
  各自语言表的"动词+结果名词"锚定形状承担（"Вы получите визу." 拦截，
  "Вы получите ответ" 保持开放），保加利亚语锚定形状同样按结果名词限定
  （"Ще получите виза" 拦截，"Ще получите потвърждение по имейл" 保持开放）。
  往该形状加裸词干前必须先查它是否与任一已广告语言的普通词汇同形。
- 条件句语义（第 40 轮记录，未修）："Jeśli dostaniesz wizę, zadzwoń do nas."
  这类条件句在肯定与否定两极都被判为 claim。严格的条件守卫（jeśli/gdy/jeżeli
  开头的句子不判断言）是语义收口，需先定案再补失败测试；现状宁可错拦。
- 句首 hedge 的结构性边界：`_leading_hedge_end` 只匹配首子句**开头**，带显式主语
  的 hedge（"Ten wynik nie oznacza, że…"、"Taka pozycja nie znaczy, że…"）不在
  句首，跨逗号屏蔽不生效，其 żebro 从句内的 claim 会被拦。修复需谨慎（`.*` 型
  hedge 会改变 blank-out 语义），先加失败测试。
- pl 裸将来时的动词→名词窗口不得跨越 "pyta"+n/ń 话题词（"kilka pytań o pracę"
  承诺的是提问不是工作）。守卫必须带变音符（pyta[nń]）；其它话题修饰语（如
  "sprawy dotyczące…"）仍可能被读成承诺，需真实回复语料复核。注意控制台编码：
  修改本文件时 ń 等非 ASCII 字面量经 GBK 控制台会 mojibake（曾有 [nÅ„] 写入），
  必须用 UTF-8 文件方式编辑。
- 性能基线（复审者实测，/chat 策略层）：良性消息安全扫描 ~3-5ms、Cf 双变体
  ~8.5ms、全语言 claim 路径 ~6ms，整体策略开销 ~12ms/请求，相对模型延迟可忽略；
  全语言 consulted 路径的 probe 与 pattern 编译均有缓存。
- 报告字段各自受 1200 字符约束，但没有整份报告的总长度上限：六个字段各 1180 字符的报告
  会被接受。`lucky_practices` 已限制为 8 条，WordPress 客户端把报告拼回历史时仍需截断。
- `_require_user_text` 中的提示窗口检查在当前 schema 上限（历史 12 加新消息 12，共 24）
  下不会触发，是防止将来缩小窗口的防御性保留，不是可达路径。
- 地名标签按 200 字符截断并追加省略号，可能在词中切断；这是刻意边界，不是缺陷。
- geocoder 排队上限 5 秒，缓存命中不消耗限频令牌。

## Recommended Next Steps

1. 阅读 `proposal.md`、`design.md`、四个 specs、`tasks.md` 与本文档的
   `Remaining Work`。
2. 确认 HEAD 与分支：当前为 `main` @ `0a86212`；早期文档写过的
   `codex/astral-counsel`、`5637558`、`96a055b`、`9ab3e38` 均已过期，实现工作树
   `C:\Users\Administrator\.codex\worktrees\astral-counsel\命理大师` 只是历史快照，
   不要在那里继续开发。
3. 拿到用户提供的 OAuth 凭据后运行 `configure-commerce.sh`（先 dry-run），再完成
   Task 10.4 的真实登录验收（RS256 校验已就位，不再需要前置改造）。
4. 任何领域改动（安全、语言、确定性、来源隔离）都必须先加失败测试再改实现，
   并重新跑 Python、PHP 与 Playwright 三套测试。
5. 收口完成后运行 `openspec verify-change`，再执行 `openspec archive-change`。

## Definition of Done

只有同时满足以下条件才可关闭本 change：

- 39/39 tasks 完成。
- `openspec validate add-astral-counsel-channel --strict` 通过。
- Python、PHP、Playwright 和真实站点验收全部通过。
- 匿名用户可从 `/astralcounsel/` 和 `/zh/astralcounsel/` 完成多轮占卜并获得最终报告。
- 模型语言跟随用户输入，静态界面语言独立。
- Google 登录可用，登录后显示姓名且不泄露邮箱或 Token。
- 未登录用户无法结账或留言，但仍可匿名完成占卜。
- 管理员默认登录入口不可见，保密入口和失败限频有效。
- 默认页面、REST、提示词和日志不泄露知识来源。
- `astral_sources=1/0` 的会话级行为符合规格。
- FastAPI 仅监听本机，模型固定且无静默回退。
- 回滚流程已实测并可恢复站点状态。
