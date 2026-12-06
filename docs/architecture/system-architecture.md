# YiYaYo 系统架构（v0.2 · 双区域 · 自建语音）

> 状态：Draft v0.2（对应 OpenSpec change `yiyayo-foundation`）
> 关联：`docs/planning/decisions.md`、`docs/tech-stack.md`

## 0. 设计原则

1. **双区域、同基线**：CN 与 Global 各一套集群，Helm Chart 相同，差异只在 overlay。
2. **语音自建**：ASR/LLM/TTS 跑在自有 GPU 节点池，云 API 仅作降级。
3. **数据不出境**：用户数据默认留在所属区域；跨区只传聚合指标（需评估）。
4. **两个部署单元**：`api-server`（Go 模块化单体）+ `ai-orchestrator`（Python）。
5. **一切可替换**：模型、支付、存储、CDN 均通过适配层隔离。

## 1. 全景

```
┌────────────────────────── 客户端 ──────────────────────────┐
│ Flutter App (iOS/Android)   Next.js 官网/Web 学习端   Admin  │
└───────────────┬──────────────────────────────┬──────────────┘
                │ 中国大陆                       │ 海外
      ┌─────────▼─────────┐          ┌─────────▼─────────┐
      │ 阿里云/腾讯云 CDN  │          │    Cloudflare     │
      │ WAF · SLB · DNS    │          │ WAF · CDN · R2    │
      └─────────┬─────────┘          └─────────┬─────────┘
                │                               │
      ┌─────────▼─────────┐          ┌─────────▼─────────┐
      │  CN K8s (ACK/TKE) │          │  Global K8s (EKS) │
      │  ingress-nginx    │          │  ingress-nginx    │
      │  api-server (Go)  │          │  api-server (Go)  │
      │  ai-orchestrator  │          │  ai-orchestrator  │
      │  LiveKit (self)   │          │  LiveKit (self)   │
      │  GPU pool (L20)   │          │  GPU pool (L20)   │
      └─────────┬─────────┘          └─────────┬─────────┘
                │                               │
      ┌─────────▼─────────┐          ┌─────────▼─────────┐
      │ RDS PG / Redis    │          │ RDS PG / Redis    │
      │ ClickHouse / OSS  │          │ ClickHouse / R2   │
      │ NATS              │          │ NATS              │
      └───────────────────┘          └───────────────────┘
```

## 2. 客户端

- **Flutter App**：Riverpod + Drift（离线）+ `livekit_client`（WebRTC）；按区域配置 API 域名与支付渠道；CN 包与海外包同一代码、不同 flavor。
- **Next.js 官网/Web 学习端**：SSG/ISR；区域化定价与支付；海外走 Cloudflare，CN 走国内 CDN。
- **Next.js Admin**：独立域名，强制 MFA；按区域部署，CN 后台仅 CN 数据。

## 3. 边缘与接入

| 能力 | 中国大陆 | 海外 |
|---|---|---|
| CDN | 阿里云 CDN / 腾讯云 CDN | Cloudflare |
| WAF/DDoS | 云 WAF + 高防 | Cloudflare WAF |
| 入口 | SLB → ingress-nginx | Cloudflare → ingress-nginx |
| 对象存储 | OSS / COS | R2 |
| 证书 | 云证书 / cert-manager | cert-manager + Cloudflare DNS-01 |
| 防刷 | 图形/短信验证 + 风控 | Turnstile + 限流 |

## 4. 业务服务（api-server）

模块与 v0.1 一致：`identity`、`catalog`、`learning`、`billing`、`growth`、`notification`、`admin`、`platform`。

新增区域相关：

- `identity`：区域归属、手机号/微信/Apple/Google、年龄分级、CN 实名（支付场景）。
- `billing`：渠道适配器（微信/支付宝/Apple IAP/Google Play/Stripe），按区域路由。
- `catalog`：轨道（考研/职场/旅游/日常）、考试元数据、区域可见性。
- `growth`：streak、XP、每日任务、排行榜（按区域隔离）。
- `platform`：远程配置、实验、区域开关。

## 5. 自建语音链路

### 5.1 组件

```
App ──WebRTC──► LiveKit SFU ──► Agent Worker (Python)
                                    │
        ┌───────────────────────────┼───────────────────────────┐
        ▼                           ▼                           ▼
  ASR (SenseVoice/FunASR)     LLM (Qwen2.5 via vLLM)      TTS (CosyVoice2)
        │                           │                           │
        └────────────── Triton / vLLM / 自研服务（GPU）──────────┘
```

- **模型仓库**：模型权重存 OSS/R2，版本化目录；启动时拉取并校验 SHA256。
- **服务化**：LLM 用 vLLM（OpenAI 兼容 API）；ASR/TTS 用 Triton 或 FunASR/CosyVoice 官方 runtime。
- **GPU 节点池**：`gpu-llm`（L20 48GB）、`gpu-asr`、`gpu-tts`；NVIDIA GPU Operator + MIG（小模型切分）。
- **弹性**：KEDA 按队列深度/首字延迟扩缩；min replica ≥ 1，避免冷启动。
- **降级**：自建故障 30 秒内切云 API（阿里云智能语音/腾讯云/OpenAI 兼容端点）。

### 5.2 容量与延迟

| 规模 | GPU（L20） | 说明 |
|---|---|---|
| 500 DAU | 2 | 可混部 |
| 5k DAU | 7 | ASR 2 / LLM 3 / TTS 2 |
| 1万 DAU | 11 | ASR 3 / LLM 5 / TTS 3 |

延迟预算（P95）：VAD 350ms + ASR 120ms + LLM 首 token 250ms + TTS 首包 180ms + 网络 100ms ≈ 1.0s。

### 5.3 实时媒体

- LiveKit 自建，每区域 3 副本、反亲和、独立 `LoadBalancer`（443/TCP + 限定 UDP 段）。
- TURN over TLS 走 443；CN 区域使用云负载均衡 + 弹性公网 IP。
- 媒体不经过 CDN/WAF，仅信令走 HTTPS。

## 6. 数据层（每区域独立）

| 类型 | CN | Global |
|---|---|---|
| 主库 | 阿里云 RDS PostgreSQL 16 | AWS RDS / Aurora PostgreSQL |
| 缓存 | 阿里云 Redis | ElastiCache |
| 分析 | 阿里云 ClickHouse / EMR | ClickHouse Cloud / 自建 |
| 事件 | NATS JetStream | NATS JetStream |
| 媒体 | OSS | R2 |
| 备份 | OSS 跨区 + 快照 | S3 跨区 + 快照 |

- 用户数据、学习记录、录音（如开启）不跨区。
- 聚合指标（无 PII）可汇总到中心看板；跨境需做安全评估。

## 7. 内容管线（双区域分发）

```
编辑后台（任一区域）→ 课件 JSON 草稿 → 校验（schema + 版权 + 考点）
  → 审核 → 转码（Opus/HLS、AVIF/WebP）→ 版本化上传
  → 分发：OSS（CN） + R2（Global）→ CDN 预热 → 发布（按区域灰度）
```

- 课程元数据写入各区域 PostgreSQL；素材通过 manifest 同步，校验哈希一致。
- 区域可见性：考研内容仅 CN；职场/旅游/日常双区域。
- 版权到期自动下架，两区域同步执行。

## 8. K8s 拓扑

| Namespace | 工作负载 | 副本 | 资源 |
|---|---|---|---|
| `edge` | ingress-nginx | 2 | 0.5c / 512Mi |
| `app` | api-server | 3–12（HPA） | 1c / 1Gi |
| `app` | web / admin（SSR） | 2 | 0.5c / 512Mi |
| `ai` | ai-orchestrator | 2–8（KEDA） | 2c / 2Gi |
| `ai` | vllm-qwen | 1–5（GPU） | 1×L20 |
| `ai` | asr / tts | 1–3（GPU） | 1×L20 |
| `rtc` | livekit-server | 3 | 2c / 2Gi + UDP |
| `ops` | Argo CD、OTel、Grafana、Loki、Tempo | 1–2 | 1c / 1Gi |

节点池：`general`（4c16g × 3）、`realtime`（8c16g × 3）、`gpu`（L20 × N，按规模扩）。

## 9. CI/CD（多区域）

```
PR: lint → unit → build → Trivy/CodeQL → dev
main: GHCR(sha) → Argo CD(dev) → staging → prod（手动）
      镜像同步：GHCR → 阿里云 ACR（CN）
      模型：model-registry 版本 tag → 各区域拉取
```

- 每个区域独立 Argo CD，避免跨区控制面依赖。
- 数据库迁移：expand/contract，按区域 PreSync Job。
- 移动端：Fastlane → TestFlight / 各安卓渠道；CN 渠道包单独签名与合规检查。

## 10. 可观测性

- 每区域 OTel Collector → Prometheus/Loki/Tempo；Grafana 区域看板。
- 中心只接收聚合指标（延迟、错误率、成本），不接收用户数据。
- 关键 SLO：API 99.9%、语音首字 P95 ≤1.2s、支付成功率 ≥99%、崩溃率 <0.5%。
- AI 专项看板：ASR 词错率、TTS 首包、GPU 利用率、单分钟成本、降级次数。

## 11. 安全与合规

### 11.1 中国大陆

| 事项 | 说明 | 阶段 |
|---|---|---|
| ICP 备案 | 域名与 App 备案 | 上线前 |
| 公安联网备案 | 网站/App | 上线前 |
| 教育类 App 备案 | 如被认定为教育移动应用 | 上线前（如适用） |
| 生成式 AI 服务备案 | 面向公众提供生成式 AI | 上线前，预留 8–12 周 |
| 算法备案 | 推荐/生成算法 | 上线前 |
| AI 生成内容标识 | 文字/音频标识"AI 生成" | 上线前 |
| 等保 2.0 | 建议三级 | 上线后 6 个月内 |
| 个人信息保护影响评估 | PIA | 上线前 |
| 未成年人模式 | 如允许未成年人注册 | 上线前 |

### 11.2 海外

- GDPR/CCPA、DPA、SCC（如涉及跨境）；Cookie 同意；数据删除与导出。
- 应用商店政策（IAP、儿童类目、AI 内容）。

### 11.3 通用

- 密钥：External Secrets + 云 KMS；禁止入库。
- 供应链：Trivy、CodeQL、SBOM、Cosign 签名。
- 录音默认不留存；开启需显式同意，7 天删除。

## 12. 成本（月，1 万 DAU）

| 项 | CN | Global |
|---|---|---|
| K8s（含 realtime） | ¥8k–12k | $1.2k–1.8k |
| GPU（11×L20） | ¥35k–55k | $5k–8k |
| 数据库/缓存/分析 | ¥6k–10k | $900–1.5k |
| CDN/存储 | ¥2k–5k | $100–400 |
| 观测 | ¥1k–3k | $200–600 |
| **合计** | **约 ¥52k–85k** | **约 $7.4k–12.3k** |

自建 GPU 是最大固定成本；低于 2k DAU 时建议先用云 API。

## 13. 演进

1. **MVP**：Global 先上线（海外华人），CN 并行备案。
2. **CN 上线**：独立集群 + 国内支付 + 生成式 AI 备案完成。
3. **降本**：模型量化、批处理、TTS 缓存、GPU 混部。
4. **扩展**：日语/韩语轨道；B 端企业培训；真人外教（可选）。
