# add-astral-counsel-channel

astral-counsel

## Document Map

- `proposal.md`：变更原因、范围和影响。
- `design.md`：架构、安全、数据、部署和回滚设计。
- `specs/`：四份可验收的行为规格。
- `tasks.md`：39 项实施任务和当前复选框进度。
- `HANDOFF.md`：当前实现快照、验证证据、已关闭关卡与回归约束、真正的剩余收口工作。

## Current Status

- 分支：`main`
- OpenSpec 进度：`39/39`，全部任务完成
- `openspec validate add-astral-counsel-channel --strict` 通过
- Task 3 在第 44 轮以两名全新只读复审者的 `CLEAN` 关闭
- 插件、Google 登录、知识内容、前端、商业权限与部署均已实现
- 线上 `/astralcounsel/` 与 `/zh/astralcounsel/` 为 `200`；站点其余部分仍为
  `LuckPlusOne is coming soon`
- 未完成：真实 Google 登录需要用户配置 OAuth 凭据，且 `verify_id_token()` 必须先由
  HS256 换成 Google JWKS 的 RS256 校验

接手前先阅读 `HANDOFF.md`，其中列出当前快照、验证证据与真正剩余的收口工作。
