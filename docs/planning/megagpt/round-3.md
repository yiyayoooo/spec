# Round 3 · 技术架构与实时语音链路

**参与角色**：Architect（AR）、AI Engineer（AI）、Security & Compliance（SC）、DevOps（DO，观察员）
**输入**：PRD v0.1、课件规范 v0.1
**输出**：`docs/architecture/system-architecture.md`、`docs/tech-stack.md`、`openspec/changes/yiyayo-foundation/design.md`

---

## 1. 角色设定

```
AR: 你是系统架构师。你的约束是 6–8 人团队、6 个月 MVP、必须跑在 K8s 上、
    必须能扩展到多地区。你反对任何"为了架构而架构"的拆分。

AI: 你是实时语音 AI 工程师。你负责 ASR/LLM/TTS 链路、延迟预算、降级策略、
    成本模型。你必须给出每一段延迟的具体数字与依据。

SC: 你是安全与合规负责人。你关注儿童数据、内容安全、支付合规、
    供应链安全。任何"先上线再补合规"的方案你必须否决。
```

## 2. 讨论记录

**AR（提案）**：两个部署单元——`api-server`（Go 模块化单体）+ `ai-orchestrator`（Python）。理由是扩缩容特性不同：业务 API 是 CPU/IO 型、语音编排是长连接 + 外部 API 等待型。

**AI（补充）**：实时链路不能走 HTTP 轮询。方案：客户端 WebRTC 接入 LiveKit SFU，Python Agent Worker 加入房间，处理 VAD → 流式 ASR → LLM → 流式 TTS。

**AI（延迟预算）**：

| 阶段 | 预算 | 依据 |
|---|---|---|
| VAD 端点 | 350ms | 300–400ms 停顿判定，低于 300 误触发率高 |
| ASR partial | 150ms | 流式识别增量 |
| LLM 首 token | 400ms | 小模型 + 短上下文 |
| TTS 首包 | 250ms | 按句流式合成 |
| 网络/缓冲 | 100ms | 含 jitter buffer |
| 合计 | 1.25s | 目标 P95 ≤ 1.2s，需留优化余量 |

**SC（质疑）**：WebRTC 需要 UDP 端口与 TURN，Cloudflare 代理无法直接转发。网络暴露面如何控制？

**DO（回应）**：LiveKit 用独立 `LoadBalancer` Service，仅开放 443/TCP（TURN over TLS）与限定 UDP 段；Cloudflare 只代理 HTTP 入口，RTC 走独立 DNS 记录，WAF 不适用但可用云防火墙 + 端口白名单。

**AR（裁决）**：
- 客户端 Flutter；Web 用 Next.js；不追求一套代码全端。
- 后端 Go + Python 双栈；MVP 不拆微服务。
- 数据：PostgreSQL 主库 + Redis + ClickHouse + NATS + R2。
- 部署：托管 K8s + Helm/Kustomize + Argo CD；Cloudflare 负责边缘。

**AI（成本）**：1 万 DAU、人均 10 分钟语音/日，ASR+TTS+LLM 月成本约 $1.5k–4k，取决于供应商与缓存命中率。必须做 TTS 缓存与分级模型。

**SC（合规）**：三条硬要求：
1. 原始录音默认不落盘；调试采样需家长同意且 7 天删除。
2. 儿童账号禁止个性化广告标识符与精确位置。
3. 内容安全需"输入 + 输出"双向过滤，并保留人工复核通道。

**AR（接受）**：写入 design.md 的 D9 与风险表。

## 3. 关键分歧与结论

| 分歧 | 观点 A | 观点 B | 裁决 |
|---|---|---|---|
| 是否上服务网格 | 长期需要 mTLS | MVP 运维成本高 | 暂不上，先用 NetworkPolicy，V1 评估 Linkerd |
| 是否自建 ClickHouse | 成本低 | 运维重 | MVP 用托管，量大后自建 |
| 是否用 API Gateway 产品 | Kong/APISIX 功能全 | ingress 已够用 | MVP 用 ingress-nginx + 应用层鉴权 |
| LLM 供应商 | 单一最优模型 | 多供应商降级 | 适配层 + 主备两家 |

## 4. 产出与待办

- ✅ 系统架构 v0.1、技术选型 v0.1、OpenSpec design.md
- ✅ 延迟预算、成本模型、降级矩阵
- ⏳ 待办：LiveKit 压测（3 节点、500 并发房间）验证 P95
- ⏳ 待办：儿童语音 ASR 词错率基准（目标 ≤ 12%）
- ⏳ 待办：确认首批市场，决定 ASR/TTS 供应商组合
