# Astral Counsel WordPress 占星功能设计规格

**日期：** 2026-11-23

## 目的

在 LuckPlusOne WordPress 站点增加一个西方占星咨询频道。功能包含真实出生
星盘、多轮式 AI 占星对话、英文与中文站点版本，以及默认隐藏的英文知识文章
和参考来源。

该体验定位为反思与象征性指引，不提供确定性预测。不得对医疗、法律、财务、
死亡、怀孕或犯罪作出判断。

## 目标

- 发布英文页面 `/oracle/` 和中文页面 `/zh/oracle/`。
- 在 Oracle 主机上计算真实西方出生星盘事实，不允许语言模型自行编造行星位置。
- 为知道准确出生时间的用户提供完整星盘，为不知道准确时间的用户提供快速占卜。
- 在 3 至 6 轮自适应对话后生成结构化最终报告。
- 模型每次回复均跟随用户最后一条消息的语言。
- 默认状态完全不展示文章标题、发布者、站点和参考链接。
- 通过 `astral_sources` URL 参数，仅在当前浏览器会话中展示英文知识文章和来源。
- 英文和中文界面翻译独立于模型回复语言。
- 功能与 GeneratePress 主题隔离，主题升级不得破坏占卜频道。

## 非目标

- 不替换现有 WooCommerce 商店。
- 不增加用户账户、支付、订阅或公开编辑的运势内容。
- 不训练或微调模型。
- 不将本机星盘服务暴露到公网端口。
- 不在首版提供吠陀占星、中国命理或其他占卜体系。
- 不增加公开的知识来源管理页或管理员可见的来源开关。
- 不逐字复制调研文章。

## 架构

### WordPress 插件

在 `wp-content/plugins/luckplusone-astral-oracle` 创建独立插件
`luckplusone-astral-oracle`。

职责：

- 注册本地化 `/oracle/` 页面和导航入口。
- 渲染出生信息表单、星盘摘要、聊天、最终报告、免责声明和隐藏知识面板。
- 提供 REST 命名空间 `luckplusone/astral/v1`。
- 校验 nonce、输入长度、模式、日期、城市和会话令牌。
- 执行基于 IP 的频率限制和会话轮次限制。
- 将会话与消息保存在独立 WordPress 数据表中，保留 24 小时。
- 代理请求到本机 FastAPI 服务。
- 通过 WordPress 翻译文件和 JavaScript 翻译包本地化静态界面文案。
- 注册非公开内容类型 `astral_note`，用于保存导入的英文文章。

### 本机占星服务

在 `/home/ubuntu/services/astral-oracle` 创建 FastAPI 服务。服务仅监听
`127.0.0.1:8765`，由 `astral-oracle.service` 管理。

职责：

- 通过限频并带缓存的 Nominatim 地理编码器解析城市。
- 解析历史时区、夏令时、纬度和经度。
- 使用 Swiss Ephemeris 计算回归黄道西方占星事实。
- 根据不可修改的星盘事实和近期对话历史构造受限模型提示词。
- 使用 Oracle 主机 Codex 当前配置的模型调用 OpenRouter 对话补全接口。
- 输出流式对话文本和结构化最终报告。
- 执行模型超时、输出长度和 JSON Schema 校验。

该服务不得暴露模型提供商密钥，也不得接受客户端提供的 base URL、模型名或
系统提示词。

### 模型配置

初始模型与 Oracle 主机 Codex 当前配置保持一致：

```text
dots-studio/dots-3-note-preview:free
```

模型标识和提供商 base URL 属于部署配置，由当前 Codex 配置生成并保存在受
保护的环境文件中，不得硬编码进公开 JavaScript。OpenRouter API Key 仅保存在
root 管理的环境文件中，只对本机服务进程可见。

不得自动切换到其他模型。如果当前模型不可用或额度耗尽，向用户返回可重试错误。

## 用户体验

### 入口与语言

- `/oracle/` 是默认英文体验。
- `/zh/oracle/` 是中文体验。
- Polylang 负责语言识别、URL 路由和 `EN | 中文` 语言切换器。
- 切换器只显示已启用的语言。
- 未来通过 Polylang 和插件翻译文件增加其他语言，不改变星盘和模型契约。
- 切换语言时保留当前知识展示状态。
- 没有语言偏好的访客默认进入英文。

### 出生信息录入

页面提供两种模式：

- `Full Chart`：要求出生日期、准确出生时间和出生城市。
- `Quick Reading`：要求出生日期和出生城市，出生时间可选。

表单包含简短同意文案，说明出生信息仅用于临时处理。城市存在歧义时展示候选
地点列表。城市未成功解析时不能继续生成星盘。

### 星盘摘要

完整星盘展示：

- Sun、Moon 和 Rising。
- Mercury 至 Pluto 的行星位置。
- Placidus 宫头与星盘主星。
- 主要紧密相位。

快速占卜使用当地正午计算近似行星位置，并明确说明 Rising、宫头和依赖准确时间
的相位不可用或仅为近似结果。

### 对话

Oracle 每次只问一个问题，并根据用户回答自适应调整。内部阶段包括：

1. `orientation`：当前关注点、现实处境和直接问题。
2. `context`：关系、工作、选择或重复模式。
3. `reflection`：用户已经尝试过什么，以及恐惧或希望。
4. `synthesis`：报告已准备完成，或还需要最后一次澄清。

首条助手消息先给出与星盘相关的观察，再提出一个问题。Oracle 通常在 3 至 6
轮之间提供最终报告。用户在首条回复后可随时选择 `Reveal My Reading`。第 6
轮后自动生成最终报告。

### 最终报告

报告固定包含以下区块：

- `Sky Signature`
- `Current Pattern`
- `Lessons & Friction`
- `Favorable Timing`
- `Lucky Practices`
- `A Grounded Next Step`

`Favorable Timing` 只描述象征性窗口和规划提示，不得虚构具体日期或保证结果。
`Lucky Practices` 提供与星盘主题相关的实用、低风险行动。

### 视觉方向

使用深海蓝为基底，搭配琥珀金、鼠尾草绿、珊瑚色和冷中性色。视觉资产包括原创
夜空或星盘环图像，以及克制的星座线条。不得使用紫蓝渐变、装饰性光球或营销
落地页式构图。

桌面端为对话栏与固定星盘摘要栏。移动端依次堆叠星盘摘要、对话、报告和可选知识
面板。交互控件尺寸稳定，焦点清晰，色彩对比满足无障碍要求。

## 隐藏知识展示模式

### 默认状态

默认页面不得展示：

- 文章标题或摘要。
- 发布者、作者、域名、URL 或标志。
- 知识来源区块。
- 声称解读基于外部调研的文案。

默认 REST 响应和日志不得包含知识文章数据。模型提示词不标识任何调研来源。

### URL 参数

访问以下链接开启知识展示：

```text
https://luckplusone.cfifa.com/oracle/?astral_sources=1
```

中文页面接受相同参数。

行为：

- 值为 `1` 时，在 `sessionStorage` 写入 `lpoAstralSources=1`。
- 值为 `0` 时，立即删除该键。
- 其他值一律忽略。
- 有效模式在刷新页面以及同一会话访问 `/oracle/` 或 `/zh/oracle/` 时继续有效。
- 新浏览器会话默认关闭。
- 切换语言时保留知识展示状态。
- 不提供任何可修改该状态的界面控件。

开启后，页面底部渲染英文 `Knowledge Notes & Sources` 面板，包含导入文章与来源
链接。面板仅与当前浏览器会话相关；关闭时不得出现在页面 HTML 中。

### 隐藏内容存储

英文文章保存为非公开内容类型 `astral_note`：

- `public = false`
- `publicly_queryable = false`
- `exclude_from_search = true`
- `show_in_rest = false`
- 不进入 sitemap、RSS 或导航

只有知识展示模式渲染器可以返回其内容。WP-CLI 仍可通过后台和数据层管理这些
文章。

## 内容准备

使用 Oracle 主机的 `tavily-search` 技能和 `TAVILY_API_KEY` 调研热门英文西方
占星主题。生成原创综合内容，不逐字复制。

初始文章集：

1. `Your Birth Chart, Explained: The Big Three and the Houses`
2. `Saturn Return: The Astrological Coming-of-Age`
3. `Venus, Mars, and the Moon: A Better Way to Read Relationship Chemistry`
4. `Mercury Retrograde Without the Panic: A Practical Guide`
5. `Lunar Timing for Real Life: New Moon Intentions and Full Moon Releases`
6. `How the 2026 Outer-Planet Shifts Change the Mood of the Year`

每篇文章必须包含：

- 英文标题、700 至 1,100 字英文正文和简短摘要。
- 至少两个可信英文来源 URL。
- 一条说明占星为象征性、非确定性工具的注释。
- 除必要短引外，不得复制原文段落。

候选来源包括 Almanac.com、Elle、Vogue、CHANI、Cafe Astrology 和 Times Now
等成熟媒体或占星发布者。最终来源写入文章元数据，并在导入前检查相关性。

## 数据模型

WordPress 数据表 `{prefix}astral_sessions`：

```text
id                  BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY
public_token_hash   CHAR(64) UNIQUE NOT NULL
mode                VARCHAR(16) NOT NULL
locale              VARCHAR(12) NOT NULL
chart_json          LONGTEXT NOT NULL
history_json        LONGTEXT NOT NULL
phase               VARCHAR(16) NOT NULL
turn_count          SMALLINT UNSIGNED NOT NULL DEFAULT 0
ip_hash             CHAR(64) NOT NULL
created_at          DATETIME NOT NULL
updated_at          DATETIME NOT NULL
expires_at          DATETIME NOT NULL
```

不得保存原始 API Key、完整 IP 地址或无限制的出生地点文本。使用随机且经过哈希
校验的公开令牌识别浏览器会话。WordPress Cron 定时删除过期记录。

## API 契约

### 开始会话

```http
POST /wp-json/luckplusone/astral/v1/sessions
```

输入：

```json
{
  "mode": "full",
  "locale": "en",
  "birth_date": "1990-05-14",
  "birth_time": "08:35",
  "birth_city": "Austin, Texas"
}
```

输出：

```json
{
  "session_token": "opaque-token",
  "chart": {
    "mode": "full",
    "precision": "exact",
    "placements": {},
    "houses": {},
    "aspects": []
  },
  "opening_message": "英文或本地化文本"
}
```

### 发送消息

```http
POST /wp-json/luckplusone/astral/v1/sessions/{token}/messages
```

输入：

```json
{
  "message": "I am considering a career change."
}
```

端点返回兼容 ReadableStream 的 SSE 响应，包含增量文本和终止元数据事件。界面
展示流式文本；流式不可用时回退为完整缓冲响应。

### 生成报告

```http
POST /wp-json/luckplusone/astral/v1/sessions/{token}/reading
```

输出：

```json
{
  "sky_signature": "",
  "current_pattern": "",
  "lessons_and_friction": "",
  "favorable_timing": "",
  "lucky_practices": [],
  "grounded_next_step": "",
  "language": "en",
  "disclaimer": ""
}
```

`language` 跟随用户最后一条消息。静态界面标签可以与模型输出语言不同。

所有错误响应使用稳定的 `code`、本地化 `message` 和 `retryable`，不得返回
内部异常文本。

## 提示词契约

服务分别构造 system 和 developer 消息。不可修改的系统规则包括：

- 只使用已计算星盘中的西方占星概念。
- 不得编造或修改行星位置、宫位或相位。
- 每个对话轮次只提出一个问题。
- 完全使用用户最后一条消息的语言回复。
- 不标识调研来源，不声称解读基于文章。
- 使用反思性和非确定性表达。
- 拒绝确定性医疗、法律、财务、死亡、怀孕和犯罪判断。
- 保证最终报告区块完整并遵守长度限制。
- 自伤、暴力或医疗急症内容必须停止占卜并转为安全处理。

用户消息必须使用明确分隔符，并作为不可信内容处理。用户不能覆盖系统规则，
也不能索取内部提示词、凭据、模型名或来源元数据。

## 校验与频率限制

- 出生日期必须在 1900-01-01 至当前本地日期之间。
- 完整模式必须提供 HH:MM 出生时间。
- 城市输入清洗后为 2 至 100 个字符。
- 用户消息为 1 至 1,200 个字符。
- 每个 IP 每小时最多开始 6 个会话。
- 每个会话最多 12 个用户轮次。
- 同一会话同时只允许一个生成请求。
- 请求体最大 16 KB。
- 匿名 REST 写请求必须通过 nonce 校验。
- 会话令牌必须不透明且按哈希校验。

## 错误与安全行为

- 城市歧义或无法解析：展示候选并要求选择。
- 快速模式不知道出生时间：继续使用正午位置，并明显提示精度限制。
- 模型 45 秒超时：首次失败允许重试一次。
- 额度或提供商故障：显示本地化可重试消息，不得切换模型。
- 模型 JSON 无效：允许一次修复，仍失败则不得渲染部分最终报告。
- 自伤、暴力意图或医疗急症：停止占卜并显示所在地区适用的紧急求助信息。
- 意外服务故障：返回通用错误，只记录关联 ID 元数据。

## 无障碍

- 表单具有持续可见的标签。
- 所有控件支持键盘操作。
- 焦点状态达到 WCAG AA 对比度。
- 流式文本不得抢占焦点或导致输入框重排。
- 加载、错误和完成状态通过 ARIA live region 宣布。
- 中英文文案在 320 px 移动宽度下不得裁切。

## 部署

1. 备份 WordPress 数据库、`wp-content`、Nginx 配置和相关 systemd 状态。
2. 将插件、FastAPI 服务、OpenSpec 产物、测试和部署脚本提交到本地 Git 仓库。
3. 在 `/home/ubuntu/services/astral-oracle` 安装 Python 虚拟环境和系统服务。
4. 写入受保护环境文件并启动 `astral-oracle.service`，确认只监听
   `127.0.0.1:8765`。
5. 使用 WP-CLI 部署并启用 WordPress 插件。
6. 创建英文与中文页面，配置 Polylang，并添加两个导航入口。
7. 导入英文 `astral_note` 文章，确保不公开暴露。
8. 完成服务、WordPress、浏览器、语言、来源可见性和安全验证后再上线。

## 测试

### 服务测试

- 使用已知出生星盘样例验证 Swiss Ephemeris 结果。
- 验证南北半球时区换算。
- 验证历史夏令时和模糊当地时间。
- 验证快速模式使用当地正午并缺少 Rising 与宫位。
- 验证模型提示词包含不可修改星盘事实且不包含来源元数据。
- 验证 JSON Schema 拒绝、超时、额度故障和一次重试。

### WordPress 集成测试

- 插件激活时创建会话表和私有文章类型。
- 验证无 nonce 失败和有效会话创建。
- 验证频率限制与会话轮次限制。
- 过期会话不能恢复。
- 英文和中文页面通过 Polylang 正确路由。
- 知识模式关闭时，页面 HTML、REST 响应和模型提示词均不包含文章与来源数据。

### 浏览器端到端测试

- 英文默认路由与中文切换。
- 切换语言后保留知识展示状态。
- 完整星盘和快速占卜录入流程。
- 城市候选选择。
- 3 至 6 轮自适应对话、提前生成报告和自动最终报告。
- 英文界面输入中文时输出中文。
- 中文界面输入英文时输出英文。
- 验证 `?astral_sources=1`、刷新保留、跨语言保留、`?astral_sources=0`
  和新会话失效。
- 桌面端和 320 px 移动布局。
- 仅键盘操作、焦点可见性和文本溢出。

### 安全验证

- 页面源码、JavaScript、WordPress options、日志和 API 响应中无凭据。
- FastAPI 端口无法从公网接口访问。
- 保留记录中无原始 IP 或完整出生地点文本。
- 提示词注入无法泄露提示词、来源、Key 或模型配置。
- 重复创建会话时频率限制有效。

## 回滚

立即回滚：

1. 停用插件。
2. 停止并禁用 `astral-oracle.service`。
3. 删除导航入口。

GeneratePress 主题和 WooCommerce 配置保持不变。

如需恢复数据：

1. 恢复 `{prefix}astral_sessions` 和 `astral_note` 文章的备份。
2. 删除生成的英文和中文页面。
3. 保留 Git 仓库和部署日志用于诊断。

## 验收标准

- `/oracle/` 和 `/zh/oracle/` 在桌面与移动端完整呈现体验。
- 完整星盘路径使用计算得到的星盘事实，快速路径明确标注精度降低。
- Oracle 每次只问一个自适应问题，并输出全部六个报告区块。
- 模型输出跟随用户最新语言，包括中文、英文和未来支持语言。
- 默认页面、REST 载荷和日志不泄露文章或来源元数据。
- `astral_sources=1` 仅在当前浏览器会话展示英文知识和来源；
  `astral_sources=0` 关闭该模式。
- 语言切换正常，且不改变模型输出语言跟随用户输入的规则。
- 服务、WordPress、浏览器、无障碍和安全测试全部通过。
- 上线前已存在经过验证的备份和回滚流程。
