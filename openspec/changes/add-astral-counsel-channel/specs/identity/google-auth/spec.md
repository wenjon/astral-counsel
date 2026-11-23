# Spec Delta

## Purpose

定义 LuckPlusOne 的匿名优先身份体系、Google-only 客户登录、账号相关操作边界和
不公开的管理员应急登录通道。

## ADDED Requirements

### Requirement: 匿名优先访问

系统 SHALL 允许访客匿名浏览内容、使用购物车、计算星盘和进行占卜聊天，不得将
注册或 Google 登录作为这些操作的前置条件。

#### Scenario: 访客使用购物车

- **WHEN** 未登录访客浏览商品并加入购物车
- **THEN** 系统保留其购物车且不显示注册墙

#### Scenario: 访客开始占卜

- **WHEN** 未登录访客打开占卜频道
- **THEN** 系统允许其直接填写出生信息并开始对话

### Requirement: Google-only 前台登录

系统 SHALL 仅为普通用户提供 Google 登录，不得渲染邮箱/密码注册、登录、找回密码、
第三方社交按钮或默认 WordPress 登录表单。

#### Scenario: 未登录访客访问账户页

- **WHEN** 未登录访客进入 WooCommerce 账户页
- **THEN** 页面只显示 `Continue with Google`
- **AND** 不显示本地邮箱、密码或注册表单

### Requirement: Google 身份验证与账户创建

系统 SHALL 在服务端校验 OAuth state、PKCE、授权码、ID Token 和已验证邮箱；
首次出现的新 Google `sub` SHALL 创建一个 WooCommerce 客户账户。

#### Scenario: 新用户首次登录

- **WHEN** Google 返回有效且已验证的新身份
- **THEN** 系统创建客户账户、保存 Google 显示名并建立 WordPress 登录会话
- **AND** 系统不向前端返回 Google 邮箱或 Provider Token

#### Scenario: 无效 OAuth 回调

- **WHEN** state 过期、PKCE 错误、audience 错误或邮箱未验证
- **THEN** 系统拒绝登录并返回通用失败信息
- **AND** 系统不得回退到邮箱/密码登录

### Requirement: 登录用户身份展示

系统 SHALL 只向前端展示已登录用户的 `logged_in` 状态、显示名/First Name、
头像 URL 和安全账户链接。

#### Scenario: 登录用户进入占卜页

- **WHEN** 已登录用户打开占卜频道
- **THEN** 页面显示其 First Name 或 Display Name
- **AND** 不显示其 Google 邮箱或 OAuth 凭据

### Requirement: 匿名占卜会话关联

当匿名用户在占卜过程中完成 Google 登录时，系统 SHALL 将当前会话关联到该用户，
并在后续恢复时保留对话和显示名。

#### Scenario: 登录后继续匿名会话

- **WHEN** 用户已有未完成匿名会话并完成 Google 登录
- **THEN** 系统返回当前对话和报告状态
- **AND** 页面开始显示登录用户的显示名

### Requirement: 账户相关操作要求登录

系统 SHALL 要求 Google 登录后才能完成 WooCommerce 结账或提交评论，未登录用户
只能匿名使用购物车和阅读评论。

#### Scenario: 未登录用户结账

- **WHEN** 未登录用户进入结账
- **THEN** 系统阻止提交订单并显示 Google 登录入口

#### Scenario: 未登录用户留言

- **WHEN** 未登录用户尝试提交评论
- **THEN** 系统要求先完成 Google 登录
- **AND** 不提供本地账户密码表单

### Requirement: 管理员应急入口隐藏

系统 SHALL 保留一个使用现有 WordPress 管理员凭据的应急登录入口，不将其显示在
导航、页面、文章、sitemap、RSS、robots.txt 或公开登录链接中。

#### Scenario: 访问公开默认登录路径

- **WHEN** 未认证用户访问默认 `/wp-login.php` 或普通后台登录流程
- **THEN** 系统返回通用 404 响应
- **AND** 响应不暗示真实应急入口

#### Scenario: 使用有效应急入口

- **WHEN** 管理员访问部署时生成的保密入口并使用有效管理员凭据
- **THEN** 系统建立标准 WordPress 管理员会话

#### Scenario: 应急入口多次失败

- **WHEN** 同一 IP 在 15 分钟内失败达到 5 次
- **THEN** 系统继续返回通用 404 并记录安全审计事件

### Requirement: 身份凭据隔离

系统 SHALL 将 Google Client Secret、管理员密码、应急入口标识和 OAuth 临时安全
状态保存在受保护服务端位置，不得提交到 Git 或暴露给浏览器。

#### Scenario: 检查公开响应

- **WHEN** 浏览器请求登录页、账户页、占卜页或登录状态接口
- **THEN** 响应中不包含 Client Secret、原始 Google Subject、完整邮箱或管理员密码
