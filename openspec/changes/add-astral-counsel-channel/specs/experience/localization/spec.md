# Spec Delta

## Purpose

定义 Astral Counsel 的本地化行为，包括英文默认体验、中文版本、语言切换和模型
回复语言与界面语言之间的独立关系。

## ADDED Requirements

### Requirement: 英文默认站点语言

系统 SHALL 在访客没有现有语言偏好时默认提供英文占卜体验，并在 `/astralcounsel/`
提供英文页面。

#### Scenario: 新访客访问根路径

- **WHEN** 没有语言偏好的新访客打开占卜入口
- **THEN** 系统展示英文页面和英文静态界面文案

### Requirement: 中文页面与语言切换

系统 SHALL 通过 Polylang 提供 `/zh/astralcounsel/` 中文页面，并在所有占卜页面展示已启用
语言的 `EN | 中文` 切换器。

#### Scenario: 切换到中文

- **WHEN** 英文页面访客选择中文
- **THEN** 系统进入 `/zh/astralcounsel/` 并展示中文静态界面文案

#### Scenario: 切换到英文

- **WHEN** 中文页面访客选择 EN
- **THEN** 系统进入 `/astralcounsel/` 并展示英文静态界面文案

### Requirement: 可扩展的界面翻译

系统 SHALL 使用 WordPress 翻译文件和 JavaScript 翻译包本地化静态界面，使未来
新增语言无需修改星盘、认证或模型调用逻辑。

#### Scenario: 新增语言配置

- **WHEN** 管理员通过 Polylang 启用第三个语言并提供对应翻译资源
- **THEN** 语言切换器显示该语言
- **AND** 核心占卜和认证契约保持不变

### Requirement: 模型输出跟随用户输入

模型回复 SHALL 完全跟随用户最后一条消息的语言，不得受静态页面语言或语言切换器
限制。

#### Scenario: 英文界面输入中文

- **WHEN** 英文页面用户发送中文消息
- **THEN** Oracle 使用中文回复
- **AND** 页面静态标签仍保持英文

#### Scenario: 中文界面输入英文

- **WHEN** 中文页面用户发送英文消息
- **THEN** Oracle 使用英文回复
- **AND** 页面静态标签仍保持中文

#### Scenario: 其他语言输入

- **WHEN** 用户使用受模型支持的其他语言发送消息
- **THEN** Oracle 使用相同语言回复

### Requirement: 语言切换保留会话

系统 SHALL 在语言切换时保留当前匿名或登录用户的占卜会话和知识展示状态。

#### Scenario: 切换语言后继续聊天

- **WHEN** 用户已有未完成占卜会话并切换页面语言
- **THEN** 系统保留星盘、对话轮次、登录状态和知识展示状态
- **AND** 下一条回复仍跟随用户输入语言
