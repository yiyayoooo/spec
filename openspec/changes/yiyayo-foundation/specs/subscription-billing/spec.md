# Spec Delta

## Purpose

定义 Free/Plus/Pro 订阅、多渠道支付校验、跨端与跨区权益同步、退款与对账，保证账号维度权益一致可信。

## ADDED Requirements

### Requirement: 订阅计划与权益

系统 SHALL 定义 Free、Plus、Pro 三档计划，并按计划控制课程、AI 语音时长与离线下载等权益。

#### Scenario: 权益生效
- **WHEN** 用户完成支付且校验通过
- **THEN** 系统立即授予权益，App 与 Web 在 5 秒内展示最新状态

#### Scenario: 语音时长用尽
- **WHEN** 免费用户当日语音时长达到上限
- **THEN** 系统提示升级并保留非语音练习能力

### Requirement: 应用内购买校验

系统 SHALL 通过 Apple 与 Google 服务端校验收据，并以商店通知为准更新订阅状态。

#### Scenario: 首次购买
- **WHEN** 客户端提交有效收据
- **THEN** 系统校验后绑定原始交易号，重复提交不重复发放权益

#### Scenario: 续费失败
- **WHEN** 商店通知续费失败并进入宽限期
- **THEN** 系统保留权益至宽限期结束，结束后降级并通知用户

### Requirement: CN 支付渠道

系统 SHALL 支持微信支付、支付宝与国内安卓渠道支付，校验回调签名并以渠道订单号幂等处理。

#### Scenario: 微信支付回调
- **WHEN** 微信回调到达且签名校验通过
- **THEN** 系统幂等处理订单并授予权益，重复回调不重复发放

#### Scenario: 回调签名失败
- **WHEN** 回调签名校验失败
- **THEN** 系统拒绝处理、记录安全事件并告警

### Requirement: Web 支付与跨端权益

系统 SHALL 支持 Stripe 等 Web 支付，并将权益统一落在账号维度，实现跨端互通。

#### Scenario: Web 购买后在 App 生效
- **WHEN** 用户通过 Web 完成年度订阅
- **THEN** 使用同一账号登录 App 后即可使用全部权益

#### Scenario: 重复购买
- **WHEN** 用户已持有同等级有效订阅又发起购买
- **THEN** 系统提示已生效并阻止重复扣费

### Requirement: 跨区权益

系统 SHALL 按账号所属区域解析权益，跨区迁移后按迁移协议保留或重算剩余期限。

#### Scenario: 区域变更
- **WHEN** 用户账号从 Global 迁移到 CN
- **THEN** 系统在迁移完成后按协议保留剩余权益并展示差异说明

### Requirement: 退款与对账

系统 SHALL 处理退款、拒付、到期事件，并提供按日对账以发现权益与账务差异。

#### Scenario: 退款
- **WHEN** 渠道确认退款
- **THEN** 系统按剩余周期回收权益并记录退款原因与金额

#### Scenario: 对账差异
- **WHEN** 日对账发现渠道成功但系统未授予权益
- **THEN** 系统生成差异工单并自动重试补发
