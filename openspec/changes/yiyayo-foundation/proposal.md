# Proposal

## Why

YiYaYo 是一款以"嘤嘤学语"拟声命名的语言学习产品，主打"像婴儿学母语一样"的沉浸式听说训练：用户与虚拟 AI 伙伴进行实时语音对话，在真实场景中习得语言。当前项目为零起点，需要一次性确立移动端（iOS/Android）、H5 官网、管理后台与后端服务的产品基线，避免后续在架构、内容与合规上返工。

## What Changes

- 新建 Flutter 移动端（iOS/Android 单代码库），支持实时语音对话与离线学习。
- 新建 Next.js H5 官网（营销 + 落地页 + Web 学习入口）与 Next.js 管理后台（课程、用户、订阅、运营、数据）。
- 新建后端：Go 业务网关与领域服务 + Python AI 编排服务（ASR/LLM/TTS 链路）+ LiveKit 实时音频。
- 建立 K8s 部署基线（Helm + Argo CD GitOps），Cloudflare 承担 DNS/WAF/CDN/R2 媒体分发。
- 建立内容管线：课程结构、课件版本与审核发布、版权元数据。
- 建立订阅与支付能力（App 内购 + Web 支付），支持跨端权益同步。
- 以 OpenSpec 作为全流程规格追踪载体（本仓库 `spec/`）。

## Capabilities

### New Capabilities
- `account-identity`: 注册登录、儿童/家长监护、多端会话与账号数据权利。
- `course-catalog`: 课程/单元/课时/活动结构、课件版本发布与版权元数据。
- `learning-session`: 学习会话生命周期、练习判分、间隔复习与离线同步。
- `voice-tutor`: 实时语音陪练的对话、打断、纠错策略、内容安全与降级。
- `admin-console`: 课程内容管理、用户订阅管理、运营配置、数据看板与审计。
- `subscription-billing`: 订阅计划、App 内购与 Web 支付校验、权益同步与对账。

### Modified Capabilities
<!-- 无：本变更为绿地基线 -->

## Impact

- 全新代码仓库与基础设施，无存量兼容负担。
- 依赖外部服务：Apple/Google 应用商店、支付渠道、ASR/TTS/LLM 供应商、Cloudflare。
- 合规影响：涉及未成年人数据（COPPA/GDPR-K/PIPL），内容版权（教材、影视、新闻素材）需授权链路。
- 交付节奏：以 6 个月 MVP 为目标，分 4 个里程碑（见 `docs/planning/roadmap.md`）。
