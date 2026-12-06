# YiYaYo 技术选型（v0.2）

> 状态：Draft · 对应 `docs/planning/decisions.md` D-001～D-006

## 1. 一览

| 层 | 选型 | 版本基线 | 说明 |
|---|---|---|---|
| 移动端 | Flutter + Dart | 3.29 / 3.7 | 双端单代码库；CN/海外 flavor |
| 移动端状态/存储 | Riverpod + Drift | 2.x | 离线优先 |
| 实时客户端 | livekit_client + flutter_webrtc | 稳定版 | 双向语音、barge-in |
| Web/官网 | Next.js + TypeScript | 15.x | SSG/ISR、区域化定价 |
| 管理后台 | Next.js + shadcn/ui + TanStack | 15.x | 独立域名、MFA |
| 业务后端 | Go + Gin/Kratos | 1.23+ | 模块化单体 |
| AI 编排 | Python + FastAPI + LiveKit Agents | 3.11 | 流式编排、降级 |
| ASR | SenseVoice-Small / FunASR Paraformer | 最新稳定 | 中英混说、流式 |
| LLM | Qwen2.5-14B-Instruct（主）/ 7B（轻量） | 最新稳定 | vLLM 部署，INT8/AWQ |
| TTS | CosyVoice2 | 最新稳定 | 流式、中英混读、多音色 |
| 推理服务 | vLLM + Triton Inference Server | 最新稳定 | OpenAI 兼容 + 高性能 |
| GPU | NVIDIA L20 48GB（主）/ A10 24GB（备） | - | 云上按需/预留 |
| 编排 | Kubernetes + Helm + Kustomize + Argo CD | 1.30+ | 双区域同基线 |
| CN 云 | 阿里云 ACK / 腾讯云 TKE | - | 按团队熟悉度二选一 |
| 海外云 | AWS EKS / GCP GKE | - | 单区域起步 |
| CN 边缘 | 阿里云 CDN + WAF + OSS | - | Cloudflare 不覆盖大陆 |
| 海外边缘 | Cloudflare（CDN/WAF/R2/Turnstile） | - | 一站式 |
| 主库 | PostgreSQL | 16 | 事务数据 |
| 缓存 | Redis | 7.x | 会话/限流 |
| 分析 | ClickHouse | 24.x | 行为与成本看板 |
| 事件 | NATS JetStream | 2.10 | 轻量事件总线 |
| 支付 | 微信/支付宝/Apple IAP/Google Play/Stripe | - | 区域路由 |
| 观测 | OTel + Prometheus + Loki + Tempo + Grafana + Sentry | - | 区域独立 |
| 密钥 | External Secrets + 云 KMS | - | 不入库 |

## 2. 自建 vs 云 API

| 维度 | 自建开源 | 云 API |
|---|---|---|
| 固定成本 | 高（GPU 常驻） | 低 |
| 边际成本 | 低 | 高 |
| 延迟可控 | 高 | 中 |
| 数据合规 | 好（数据不出域） | 需评估 |
| 运维 | 重（GPU、模型、扩缩容） | 轻 |
| 质量 | 需调优 | 开箱即用 |

**结论**：开发期用云 API（快速验证），上线前切自建；低于 2k DAU 自建不划算。

## 3. 模型许可（需法务逐项确认）

| 模型 | 许可（公开信息） | 商用注意 |
|---|---|---|
| Qwen2.5 7B/14B/32B | Apache 2.0（多数尺寸） | 保留版权声明；确认具体版本 |
| CosyVoice2 | Apache 2.0 | 确认权重与代码分别的许可 |
| FunASR / SenseVoice | MIT / Apache 2.0（组件不同） | 逐个组件确认，含模型权重条款 |

禁止使用许可不明或仅限研究的权重。上线前输出一份 `docs/compliance/model-licenses.md`。

## 4. GPU 与容量

| 模型 | 显存（INT8/AWQ） | 单卡并发（估） |
|---|---|---|
| Qwen2.5-14B | ~18–22GB | 25–35 |
| Qwen2.5-7B | ~9–11GB | 50–70 |
| SenseVoice-Small | ~2–4GB | 50–100 路流式 |
| CosyVoice2 | ~6–10GB | 30–50 路流式 |

- 1 万 DAU（人均 8 分钟、峰值 3%）约需 11×L20。
- 可用 MIG 把 ASR/TTS 切到更小切片，提高利用率。
- 预留 30% 峰值余量；GPU 节点用 Karpenter/集群自动扩缩。

## 5. 双区域服务映射

| 能力 | CN | Global |
|---|---|---|
| K8s | ACK / TKE | EKS / GKE |
| 对象存储 | OSS / COS | R2 |
| CDN | 阿里云/腾讯云 CDN | Cloudflare |
| 短信 | 阿里云/腾讯云短信 | Twilio / SES |
| 推送 | 厂商推送（华为/小米/OPPO/vivo）+ APNs | FCM + APNs |
| 实名 | 运营商三要素（支付场景） | 不需要 |
| 支付 | 微信、支付宝、IAP、安卓渠道 | Stripe、IAP、Google Play |

## 6. 版本与升级

- 镜像 distroless、固定 digest；模型版本固定 tag + SHA256。
- Renovate 每周升级依赖；安全补丁 48 小时内合并。
- 模型升级单独开 OpenSpec change，需 A/B 与回滚方案。
- K8s 与云服务遵循 N-1 策略。

## 7. 禁止事项

- 禁止在业务代码直接调用模型 SDK（必须经 `ai-orchestrator` 适配层）。
- 禁止把模型权重提交到 Git（走对象存储 + 版本清单）。
- 禁止生产使用 `latest` 镜像或未固定模型版本。
- 禁止跨区域传输用户原始数据（含录音、转写）。
