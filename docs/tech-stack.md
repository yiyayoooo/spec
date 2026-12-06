# YiYaYo 技术选型

> 状态：Draft v0.1 · 对应 OpenSpec change `yiyayo-foundation`

## 1. 一览

| 层 | 选型 | 版本基线 | 为什么 |
|---|---|---|---|
| 移动端 | Flutter + Dart | 3.29 / Dart 3.7 | 单代码库双端；音频、WebRTC、离线库生态成熟；动画可控 |
| 移动端状态 | Riverpod | 2.x | 编译期安全、易测试、无 BuildContext 依赖 |
| 移动端本地库 | Drift (SQLite) | 2.x | 类型安全 SQL、迁移可测、支持复杂查询 |
| 移动端实时 | flutter_webrtc + livekit_client | 最新稳定 | 与 LiveKit 服务端配套，支持 AEC/降噪 |
| H5 / 官网 | Next.js (App Router) + TypeScript | 15.x / TS 5.x | SSG/ISR、SEO、多语言、边缘友好 |
| 管理后台 | Next.js + shadcn/ui + TanStack Query/Table | 15.x | 与官网同栈、组件可控、表格能力强 |
| 样式 | Tailwind CSS | 4.x | 设计令牌统一、构建产物小 |
| 业务后端 | Go + Gin/Kratos | 1.23+ | 低内存、高并发、部署简单、招聘面广 |
| AI 编排 | Python + FastAPI | 3.11/3.12 | AI SDK 生态、异步流式处理成熟 |
| 实时媒体 | LiveKit (SFU) + Agent SDK | 1.x | 开源自托管、WebRTC 完整、支持 Agent 模式 |
| 契约 | Protobuf (buf) + OpenAPI 3.1 | - | 单一事实源、破坏性变更可检测 |
| 主库 | PostgreSQL | 16 | 事务可靠、JSONB 支持课件、分区成熟 |
| 缓存 | Redis | 7.x | 会话、限流、配置缓存 |
| 分析库 | ClickHouse | 24.x | 事件量大、聚合快、看板友好 |
| 事件总线 | NATS JetStream | 2.10 | 轻量、K8s 友好、支持持久化与重放 |
| 对象存储 | Cloudflare R2 | - | S3 兼容、无出网费、与 CDN 同厂 |
| CDN/边缘 | Cloudflare（CDN/WAF/Turnstile/Workers/Images/Stream） | - | 一站式、规则灵活、全球节点 |
| 容器编排 | Kubernetes（EKS/GKE/ACK）+ Helm + Kustomize | 1.30+ | 托管降低运维；overlay 管环境差异 |
| GitOps | Argo CD | 2.x | 声明式、可审计、支持审批同步 |
| IaC | Terraform + Terragrunt(可选) | 1.9+ | 云资源可复现 |
| CI | GitHub Actions | - | 与代码托管一体，生态成熟 |
| 移动发布 | Fastlane + TestFlight / Play Console | - | 自动化签名与分发 |
| 观测 | OpenTelemetry + Prometheus + Loki + Tempo + Grafana + Sentry | - | 厂商中立，trace/metric/log 关联 |
| 密钥 | External Secrets Operator + 云 KMS | - | 密钥不入库、可轮换 |
| 支付 | App Store / Google Play Billing + Stripe + RevenueCat(可选) | - | 覆盖双端内购与 Web 支付 |
| 推送 | FCM + APNs（经统一 notification 服务） | - | 双端标准通道 |

## 2. 关键取舍

### 2.1 为什么 Flutter 而不是 React Native

| 维度 | Flutter | React Native |
|---|---|---|
| 音频/实时 | `flutter_webrtc` 成熟，AEC 可调 | 依赖第三方原生模块，版本耦合 |
| UI 一致性 | 自绘引擎，双端像素一致 | 原生组件差异需额外适配 |
| 团队复用 | Dart 需学习 | 若团队是 TS 栈更顺 |
| Web 复用 | Flutter Web 适合学习端，不适合营销站 | RN Web 同理 |

结论：App 用 Flutter；Web 用 Next.js，各取所长，不追求"一套代码全端"。

### 2.2 为什么 Go + Python 双后端

- Go 承担高 QPS、低延迟的业务 API（课程、进度、支付回调）。
- Python 承担 AI 编排（流式 ASR/LLM/TTS、Prompt、内容安全），SDK 与模型生态无可替代。
- 两者通过 gRPC/HTTP 内部通信；对外只暴露 api-server，ai-orchestrator 仅内网可达。

### 2.3 为什么先模块化单体

MVP 团队 6–8 人，微服务会带来 3 倍以上的运维与联调成本。模块化单体（清晰的包边界 + 独立 schema）在需要时可按模块拆分，迁移成本可控。

### 2.4 为什么不直接上 Kafka

NATS JetStream 在 < 10 万事件/秒的场景足够，运维简单（单二进制 + 少量内存）。当事件量或生态需求（Connect、Streams）上来后再迁移。

### 2.5 为什么自建 LiveKit 而不是纯云服务

- 成本：按分钟计费的云 RTC 在 1 万 DAU 时远高于自建。
- 可控：Agent Worker 需要与自有 ASR/TTS 深度集成。
- 兜底：保留 LiveKit Cloud 作为区域故障时的切换目标。

## 3. 版本与升级策略

- 运行时镜像使用 distroless，固定 digest。
- 依赖升级由 Renovate 每周提 PR；安全补丁 48 小时内合并。
- K8s 与云服务版本遵循 N-1 策略，每季度评估升级。
- Flutter/Next.js 大版本升级单独开 OpenSpec change，禁止夹带业务改动。

## 4. 禁止事项

- 禁止把供应商 key 写入仓库或前端包。
- 禁止在业务代码中直接调用 ASR/LLM/TTS SDK（必须经适配层）。
- 禁止绕过 `packages/contracts` 手写客户端模型。
- 禁止在生产环境使用 `latest` 镜像或未固定版本的 Helm chart。
