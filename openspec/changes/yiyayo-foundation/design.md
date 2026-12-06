# Design

## Context

见 `proposal.md`。本设计面向零起点、6 个月内交付 MVP 的团队（初期 6–8 人），同时要满足后续多语言、多地区扩展。核心约束：

- 实时语音对话要求端到端 P95 ≤ 1.2s，移动网络下不可依赖长连接轮询。
- 儿童用户为主，内容安全、监护与数据合规是硬约束。
- 内容（课程/音频/视频）体积大、更新频繁，需 CDN 与版本化分发。
- 团队规模小，基础设施必须可托管、可 GitOps、可观测。

## Goals / Non-Goals

**Goals:**
- 单代码库覆盖 iOS/Android，Web 端覆盖官网与学习入口，后台覆盖内容/运营/客服。
- 实时语音链路可替换供应商（ASR/LLM/TTS 均可降级或切换）。
- 全链路规格追踪（OpenSpec）+ 全链路可观测（OTel）。
- 以 K8s 为唯一运行时，环境（dev/staging/prod）配置差异只通过 overlay 表达。

**Non-Goals:**
- MVP 不做自研 ASR/TTS 模型训练，先用托管服务 + 可替换适配层。
- MVP 不做中国大陆独立部署（涉及 ICP、数据出境评估），预留架构位。
- MVP 不做社交/社区功能与 UGC 内容。

## Decisions

### D1 客户端：Flutter 单代码库（而非 React Native）

理由：音频/实时通信与离线数据库生态成熟（`flutter_webrtc`、`just_audio`、`drift`）；自绘 UI 对动画与儿童交互更可控；AOT 性能与包体优于 RN 新架构初期方案。

替代方案：React Native（团队若以 TS 为主可换，业务层用 BFF 隔离，迁移成本可控）；原生双端（人力翻倍，不选）。

### D2 Web：Next.js 15 App Router + TypeScript

- 官网：SSG/ISR，SEO 与多语言（`next-intl`），静态资源走 Cloudflare CDN。
- Web 学习端：与 App 共用 BFF API，音频仍走 WebRTC（LiveKit Web SDK）。
- 管理后台：独立 Next.js 应用（独立构建、独立域名、独立 RBAC 入口），避免官网包体与后台权限耦合。

### D3 后端：Go 业务服务 + Python AI 编排（而非全 Python 或全 Go）

- Go：网关、身份、课程、学习、订阅、通知。理由：低内存、高并发、部署简单。
- Python：`ai-orchestrator`（ASR/LLM/TTS 编排、Prompt 管理、内容安全）、`content-pipeline`（素材转码、字幕对齐、课件校验）。理由：AI 生态与 SDK 齐全。
- 服务间：gRPC（内部）+ REST/JSON（对外），Protobuf 为唯一契约来源（`buf` 管理）。

替代方案：模块化单体（初期更快，但实时链路与业务链路扩缩容特性不同，故拆两个部署单元即可，不做过度微服务化）。**实际落地：MVP 采用"2 个部署单元 + 模块化包结构"（api-server、ai-orchestrator），随团队扩张再拆服务。**

### D4 实时语音：LiveKit SFU + Agent Worker

链路：Flutter/Web（WebRTC）→ LiveKit（K8s，TURN 由 LiveKit 自带或 Cloudflare Calls）→ Python Agent Worker（VAD/端点检测 → 流式 ASR → LLM 流式生成 → 流式 TTS → 回推音频轨道）。

关键参数：Opus 24–32kbps、16kHz 单声道；VAD 端点 300–500ms；LLM 首 token 目标 <400ms；TTS 首包 <300ms；客户端 jitter buffer 60–120ms。

替代方案：纯 WebSocket 流式（实现简单但弱网体验差、无回声消除）；Twilio/声网（成本高、可控性差）。

### D5 数据存储

| 数据 | 选型 | 说明 |
|---|---|---|
| 事务数据（账号/课程/订单/进度） | PostgreSQL 16 | 主从 + PgBouncer；按 `user_id` 分区大表 |
| 会话/限流/配置缓存 | Redis 7（Cluster 可选） | TTL 策略，禁止当持久存储 |
| 学习行为与语音质量事件 | ClickHouse | 批量写入，支撑看板与漏斗 |
| 对象存储（音频/图片/视频） | Cloudflare R2（S3 兼容） | 免出网费，CDN 直连 |
| 事件总线 | NATS JetStream | 轻量、K8s 友好；规模上来后换 Kafka |
| 搜索（课程/词条） | PostgreSQL 全文（MVP）→ OpenSearch | 避免早期引入额外组件 |

### D6 部署与交付

- 集群：托管 K8s（EKS/GKE/ACK 任一），3 AZ；节点池分离 `general` / `realtime`（LiveKit 需稳定 CPU 与 UDP）。
- 交付：Helm Chart + Kustomize overlay；Argo CD GitOps（prod 手动 sync 审批）；镜像 GHCR，不可变 tag（`sha-<commit>`）。
- 入口：Cloudflare →（Tunnel 或 LB）→ ingress-nginx；`external-dns` 管理记录；`cert-manager` 签发证书。
- 弹性：HPA（CPU/RPS）+ KEDA（NATS 积压）；PDB 保证滚动更新；`topologySpreadConstraints` 跨 AZ。
- 数据库变更：expand/contract 两阶段，迁移以 Job 形式在 Argo CD PreSync 执行。

### D7 Cloudflare 边界

DNS、WAF、DDoS、Bot Management、Turnstile（注册/登录防刷）、Rate Limiting（AI 接口单独规则）、CDN 缓存（静态资源 1 年 immutable，API 不缓存）、R2（媒体源站）、Images（响应式图片）、Stream（点播视频，可选）、Logpush（→ R2/S3 供审计）、Workers（边缘重定向与灰度分流）。

### D8 可观测与 SLO

- 客户端：Sentry（崩溃/ANR）+ 自建埋点（OTel mobile）。
- 服务端：OTel SDK → Collector → Tempo（trace）/ Prometheus（metrics）/ Loki（logs）；Grafana 统一看板。
- SLO：API 可用性 99.9%；语音首字延迟 P95 ≤ 1.2s；支付成功率 ≥ 99%；崩溃率 < 0.5%。

### D9 安全

- 身份：OIDC，JWT（RS256，15 分钟）+ 轮换 refresh token；管理后台独立 audience 与强制 MFA。
- 服务间：命名空间隔离 + NetworkPolicy；后续引入 Linkerd mTLS。
- 密钥：External Secrets Operator + 云 KMS；禁止密钥入库。
- 供应链：Trivy 镜像扫描、CodeQL、`npm audit`/`govulncheck`、SBOM（Syft）、镜像签名（Cosign）。
- 儿童数据：最小化采集（不采集精确位置/通讯录），语音默认不留存原始音频，仅保留转写与评分特征。

### D10 内容与课件

- 课件以 JSON Schema 描述（`lesson.schema.json`），活动为可组合块（audio_prompt / repeat / choice / cloze / roleplay）。
- 素材管线：上传 → 版权元数据校验 → 转码（FFmpeg，Opus/HLS）→ 对齐字幕 → 审核 → 发布（版本化对象前缀）。
- 内容来源策略见 `docs/product/courseware-design.md`：自有原创脚本为主，公版/CC 素材为辅，商业授权（BBC 等）单独签约，禁止直接搬运竞品题库。

### D11 代码仓库与规格追踪

- 单仓多包（monorepo）：`apps/mobile`、`apps/web`、`apps/admin`、`services/api`、`services/ai-orchestrator`、`packages/contracts`、`infra/`。
- 规格追踪：本 `spec` 子模块承载 OpenSpec（`openspec/specs` 为事实源，`openspec/changes` 为变更）。任何行为变更必须先有 change，再实现，再 archive。

### D12 多地区

global 优先（新加坡/法兰克福双区域读、单写）。中国大陆作为独立部署单元：独立集群、境内 ASR/TTS、ICP 备案、数据本地化；客户端按地区开关功能。

## Risks / Trade-offs

- [实时语音成本随用量线性增长] → 免费额度 + 订阅分层；TTS 结果按文本哈希缓存；小模型处理简单轮次。
- [儿童数据合规（COPPA/PIPL）] → 家长同意流、数据最小化、默认不留存原始音频、定期第三方审计。
- [内容版权风险] → 版权元数据强校验 + 授权到期自动下架 + 法务评审门禁。
- [LiveKit 运维复杂（UDP/TURN）] → 使用托管 LiveKit Cloud 作为兜底，或独立节点池 + 压测基线。
- [供应商锁定（ASR/LLM/TTS）] → 适配层 + 每类至少 2 家可用 + 降级脚本模式。
- [Flutter Web 与 Next.js 双栈维护] → Web 只做官网 + 轻量学习端，重交互引导下载 App。

## Migration Plan

绿地项目，无数据迁移。上线顺序：基础设施 → 身份/课程 → 学习会话 → 语音陪练灰度 → 订阅 → 后台数据看板。回滚：Argo CD 回退到上一 revision；数据库仅做向后兼容变更，回滚不依赖 down migration。

## Open Questions

- 首批目标市场与目标语言（决定 ASR/TTS 供应商与合规范围）。
- 是否接入 LiveKit Cloud 作为 MVP 兜底（成本 vs 运维）。
- 家庭计划的儿童子账号是否共享同一学习者档案。
