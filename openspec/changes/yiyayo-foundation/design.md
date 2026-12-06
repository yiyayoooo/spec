# Design

## Context

见 `proposal.md` 与 `docs/planning/decisions.md`。约束：8–10 人团队、30 周、双市场、自建语音、订阅制。核心矛盾是"自建 GPU 固定成本"与"成人留存/付费验证速度"，因此架构必须支持"先用云 API、后切自建"。

## Goals / Non-Goals

**Goals:**
- 双区域同基线部署，用户数据默认不出境。
- 自建语音栈可灰度替换云 API，延迟 P95 ≤1.2s。
- 订阅与支付在 CN/海外各渠道可用，权益账号维度一致。
- 内容可按区域发布，版权到期自动下架。

**Non-Goals:**
- MVP 不做真人外教、直播、UGC 社区。
- MVP 不做多语种（日语/韩语）。
- 不做跨区域实时数据同步（仅聚合指标）。

## Decisions

### D1 客户端 Flutter

单代码库双端，CN/海外用 flavor 区分 API 域名、支付渠道、合规入口；Riverpod + Drift 支持离线。替代：RN（团队若 TS 为主可换）。

### D2 Web 与后台 Next.js

官网 SSG/ISR 利于投放与 SEO；后台独立应用、独立域名、强制 MFA。替代：Vite SPA（SEO 差，不选）。

### D3 Go + Python 双栈

Go 承担业务 API 与支付回调；Python 承担流式语音编排与模型服务调用。MVP 两个部署单元，不拆微服务。

### D4 自建语音栈

- ASR：SenseVoice-Small / FunASR Paraformer，Triton 或官方 runtime，流式输出。
- LLM：Qwen2.5-14B（主）/ 7B（轻量轮次），vLLM + INT8/AWQ。
- TTS：CosyVoice2 流式，多音色（美音/英音）。
- 适配层：`asr/`、`llm/`、`tts/` 三个接口，云 API 实现用于降级与开发期。
- 替代：全托管（简单但成本高、数据出境）；纯开源但不用 GPU（质量不达标）。

### D5 LiveKit 自建

每区域 3 副本、反亲和、独立 LoadBalancer（443/TCP + 限定 UDP）；媒体不经 CDN/WAF。

### D6 双区域部署

CN：ACK/TKE + 阿里云 CDN/WAF/OSS/RDS/Redis/ClickHouse；Global：EKS + Cloudflare/R2/RDS。Helm 同基线，Kustomize overlay 管差异。Argo CD 每区域独立。

### D7 数据分区

用户、学习记录、录音（如开启）留在所属区域；跨区只传聚合指标。账号默认按区域隔离，跨区互通需单独同意与出境评估。

### D8 内容管线

课件 JSON（schema 校验）→ 审核（版权/考点）→ 转码 → 版本化上传 → 双区域分发（OSS + R2）→ 灰度发布。区域可见性由 `catalog` 控制；版权到期双区域同步下架。

### D9 订阅与多渠道支付

Free/Plus/Pro；渠道适配器：微信、支付宝、Apple IAP、Google Play、Stripe。权益以账号维度落库，渠道事件幂等处理，日对账。

### D10 增长系统

streak（含冻结）、XP/等级、每日任务、周榜（按区域隔离）。事件驱动，ClickHouse 出指标；反作弊（时长/设备/行为）在服务端判定。

### D11 可观测与 SLO

每区域 OTel → Prometheus/Loki/Tempo；AI 专项指标：ASR 词错率、首字延迟、GPU 利用率、单分钟成本、降级次数。

### D12 安全与 CN 合规

生成式 AI 备案/安全评估、算法备案、AI 生成内容标识、等保 2.0、PIA、未成年人模式；海外 GDPR/CCPA。录音默认不留存。

### D13 CI/CD 多区域

PR 校验 → 镜像 GHCR → 同步阿里云 ACR → 各区域 Argo CD。模型版本固定 tag + SHA256；模型升级单独 change。

### D14 规格流程

OpenSpec 为事实源；行为变更先改规格再改代码；每个里程碑对应独立 change。

## Risks / Trade-offs

- [GPU 固定成本高] → 开发期用云 API，2–3k DAU 后切自建；MIG 与混部提高利用率。
- [CN 生成式 AI 备案周期长] → 第 1 周启动，Global 先上线。
- [成人留存低] → streak/提醒/考试倒计时/社群；免费层给足体验。
- [模型许可风险] → 上线前完成许可清单，禁用研究许可权重。
- [双区域运维复杂] → 同基线 + 每区域独立 Argo CD；关键路径自动化。
- [支付渠道碎片化] → 适配器 + 统一权益模型 + 日对账。

## Migration Plan

绿地项目。上线顺序：Global 基础 → 内容与学习 → 语音（云 API → 自建）→ 订阅增长 → Global GA → CN 合规完成 → CN GA。回滚：Argo CD 回退 revision；模型回退到上一 tag；数据库仅向后兼容变更。

## Open Questions

- 海外华人学英语还是中文传承（当前假设英语）。
- 考研先做英语一还是英语二，是否覆盖四六级。
- 免费层是否放广告（Duolingo 模式）还是纯限量。
- 是否引入真人外教/助教（V2）。
