# Proposal

## Why

YiYaYo 是一款面向成人的英语学习产品：以实时 AI 语音陪练为核心，覆盖考研、职场、旅游三类刚需场景。市场为中国大陆 + 海外华人，采用 Duolingo 式订阅制。项目为零起点，需要一次性确立双区域部署、自建语音栈、课程与订阅基线，避免后续在合规与成本上返工。

## What Changes

- 客户端：Flutter App（CN/海外 flavor）+ Next.js 官网/Web 学习端 + Next.js 管理后台。
- 后端：Go `api-server`（模块化单体）+ Python `ai-orchestrator`；LiveKit 自建。
- 语音：自建 SenseVoice/FunASR（ASR）+ Qwen2.5（LLM，vLLM）+ CosyVoice2（TTS），云 API 仅降级。
- 部署：CN（ACK/TKE + 国内 CDN/OSS）与 Global（EKS + Cloudflare/R2）双区域，同一 Helm 基线。
- 内容：考研 / 职场 / 旅游 / 日常四条轨道，课件版本化、版权元数据、区域可见性。
- 商业：Free / Plus / Pro 订阅，微信/支付宝/IAP/Google Play/Stripe 多渠道。
- 增长：streak、XP、每日任务、周榜。
- 规格：OpenSpec 作为全流程追踪载体（本仓库 `spec/`）。

## Capabilities

### New Capabilities
- `account-identity`: 登录、区域归属、年龄分级与实名、会话与数据权利。
- `course-catalog`: 课程层级、学习轨道与考试元数据、版本发布、版权。
- `learning-session`: 会话生命周期、活动判分、模考、SRS、离线同步。
- `voice-tutor`: 实时语音陪练、角色模式、配额、安全与降级。
- `subscription-billing`: Free/Plus/Pro、多渠道支付、权益同步与对账。
- `growth-gamification`: streak、XP、每日任务、排行榜与召回。
- `admin-console`: 内容、用户订阅、支付对账、运营配置、数据与审计。

### Modified Capabilities
<!-- 无：本变更为绿地基线 -->

## Impact

- 全新代码仓库与双区域基础设施，无存量兼容负担。
- 外部依赖：阿里云/腾讯云、AWS/GCP、Cloudflare、微信/支付宝、Apple/Google、Stripe。
- 合规：CN 需 ICP/公安/教育类备案、生成式 AI 备案、算法备案、AI 内容标识、等保；海外需 GDPR/CCPA。
- 成本：自建 GPU 为主要固定成本，2–3k DAU 后体现优势。
- 交付：30 周，Global 先上线（第 24 周），CN 随后（第 30 周）。
