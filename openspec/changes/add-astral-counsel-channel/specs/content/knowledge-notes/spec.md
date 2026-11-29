# Spec Delta

## Purpose

定义默认不可见、仅对特定浏览器会话开放的英文知识文章和参考来源，并保证普通
占卜体验、接口和日志不泄露知识来源。

## ADDED Requirements

### Requirement: 默认隐藏知识来源

系统 SHALL 在未开启知识展示模式时隐藏全部文章标题、摘要、作者、发布者、域名、
URL、标志和来源区块，不得在页面提示解读基于外部研究。

#### Scenario: 默认访问占卜页

- **WHEN** 访客在没有知识参数的情况下打开 `/astralcounsel/` 或 `/zh/astralcounsel/`
- **THEN** 页面、REST 响应和模型提示词不包含文章或来源元数据
- **AND** 页面底部不存在知识面板

### Requirement: 会话级知识展示参数

当 URL 参数 `astral_sources` 的值为 `1` 时，系统 SHALL 在当前浏览器会话启用知识
展示；值为 `0` 时 SHALL 立即关闭并清除状态；其他值 SHALL 被忽略。

#### Scenario: 使用参数开启

- **WHEN** 访客访问 `/astralcounsel/?astral_sources=1`
- **THEN** 系统为当前浏览器会话启用知识展示
- **AND** 页面底部显示英文知识文章和参考来源

#### Scenario: 刷新后保留

- **WHEN** 已开启知识展示的访客刷新页面或重新访问相同语言的占卜页
- **THEN** 知识展示状态继续有效

#### Scenario: 使用参数关闭

- **WHEN** 当前页面访问 `?astral_sources=0`
- **THEN** 系统立即移除知识面板并清除会话状态

#### Scenario: 新浏览器会话

- **WHEN** 用户关闭浏览器并开始新的独立会话
- **THEN** 知识展示默认关闭

### Requirement: 知识状态与语言切换

知识展示状态 SHALL 在当前浏览器会话内跨英文和中文占卜页面保留，语言切换不得
改变该状态。

#### Scenario: 切换页面语言

- **WHEN** 已开启知识展示的访客从 `/astralcounsel/` 切换到 `/zh/astralcounsel/`
- **THEN** 中文页面继续显示知识文章和来源
- **AND** 英文文章正文保持英文

### Requirement: 私密知识内容存储

英文知识文章 SHALL 保存为不可公开查询的 WordPress 内容，不得进入公开搜索、
评论、RSS、导航、站点地图或公开 REST API。

#### Scenario: 搜索和站点地图

- **WHEN** 访客使用站点搜索、RSS 或 sitemap
- **THEN** 结果中不包含 `astral_note` 文章

#### Scenario: 直接请求隐藏文章

- **WHEN** 访客直接请求隐藏文章的单篇公开 URL
- **THEN** 系统不提供文章正文

### Requirement: 英文文章与来源质量

知识面板 SHALL 展示基于可信英文西方占星来源整理的原创文章，每篇文章包含至少
两个来源链接和非确定性说明。

#### Scenario: 知识面板内容检查

- **WHEN** 知识展示模式开启
- **THEN** 面板展示英文标题、原创正文和至少两个来源链接
- **AND** 正文不得是来源文章的逐字复制
