# Spec Delta

## Purpose

定义 Astral Counsel 的西方占星咨询行为，包括真实出生星盘、快速占卜、多轮追问、
结构化最终报告和匿名使用边界。

## ADDED Requirements

### Requirement: 匿名使用占星咨询

系统 SHALL 允许未登录用户浏览占星频道、提交出生信息、计算星盘并完成多轮占卜，
不得弹出注册墙或要求提供本地账户密码。

#### Scenario: 匿名用户完成一次咨询

- **WHEN** 未登录用户打开 `/astralcounsel/` 或 `/zh/astralcounsel/`
- **THEN** 用户可以填写出生信息、开始会话、发送消息并获得完整最终报告
- **AND** 系统不要求注册、登录或提供邮箱

### Requirement: 完整出生星盘

当用户选择完整星盘并提交出生日期、准确出生时间和出生城市时，系统 SHALL 使用
服务端计算的行星位置、Rising、Placidus 宫位和主要相位作为咨询事实来源。

#### Scenario: 完整星盘计算成功

- **WHEN** 用户提交有效的日期、时间和可解析城市
- **THEN** 页面展示 Sun、Moon、Rising、Mercury 至 Pluto、宫头和主要相位
- **AND** 后续模型回复不得改变这些计算事实

#### Scenario: 城市识别存在歧义

- **WHEN** 城市解析返回多个候选地点
- **THEN** 系统展示候选并等待用户选择
- **AND** 在选择完成前不得开始占卜

### Requirement: 快速占卜精度提示

当用户不知道准确出生时间时，系统 SHALL 允许使用出生日期和城市进行快速占卜，
使用当地正午计算近似行星位置，并明确提示 Rising 与宫位不可用或仅为近似。

#### Scenario: 快速占卜继续生成

- **WHEN** 用户选择快速占卜并提供日期和城市
- **THEN** 系统继续计算近似星盘并开始对话
- **AND** 页面持续显示时间精度限制说明

### Requirement: 多轮自适应追问

系统 SHALL 在每个对话轮次只提出一个与当前星盘和用户回答相关的问题，并通常在
第 3 至第 6 轮之间进入总结阶段。

#### Scenario: Oracle 逐轮追问

- **WHEN** 用户回答第一个澄清问题
- **THEN** Oracle 生成下一条问题或进入总结状态
- **AND** 每条回复最多包含一个需要用户回答的问题

#### Scenario: 用户提前查看报告

- **WHEN** 用户已收到至少一条 Oracle 回复并选择 `Reveal My Reading`
- **THEN** 系统停止继续追问并生成最终报告

#### Scenario: 自动进入报告

- **WHEN** 会话完成第 6 个用户轮次
- **THEN** 系统自动生成最终报告

### Requirement: 结构化最终报告

最终报告 SHALL 固定包含 `Sky Signature`、`Current Pattern`、
`Lessons & Friction`、`Favorable Timing`、`Lucky Practices` 和
`A Grounded Next Step` 六个区块。

#### Scenario: 完整报告展示

- **WHEN** 会话进入总结状态
- **THEN** 页面展示全部六个区块
- **AND** `Lucky Practices` 只包含低风险、可执行的生活建议

### Requirement: 非确定性安全边界

系统 SHALL 使用反思与象征性语言，不得给出确定性医疗、法律、财务、死亡、怀孕、
犯罪或保证结果的判断。

#### Scenario: 用户要求确定性预测

- **WHEN** 用户要求保证投资结果、疾病诊断或死亡日期
- **THEN** Oracle 拒绝该项确定性判断并转为反思性问题
- **AND** 最终报告仍可提供非确定性主题与行动建议

#### Scenario: 用户表达紧急风险

- **WHEN** 用户消息包含自伤、暴力或医疗急症内容
- **THEN** 系统停止占卜并展示适用的紧急求助提示

### Requirement: 会话保留与轮次限制

系统 SHALL 将匿名会话保留最多 24 小时，允许同一浏览器恢复未完成会话，并限制
每个会话最多 12 个用户轮次。

#### Scenario: 刷新后恢复会话

- **WHEN** 用户在同一浏览器刷新页面且会话尚未过期
- **THEN** 系统恢复原有星盘、问题和报告状态

#### Scenario: 超出轮次限制

- **WHEN** 会话已经完成 12 个用户轮次
- **THEN** 系统拒绝新消息并提示开始新会话
