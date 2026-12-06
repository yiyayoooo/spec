# YiYaYo 系统架构

> 状态：Draft v0.1（对应 OpenSpec change `yiyayo-foundation`）
> 关联：`openspec/changes/yiyayo-foundation/design.md`、`docs/tech-stack.md`

## 0. 设计原则

1. **语音优先**：所有交互围绕"听—说—反馈"闭环设计，文字是降级路径而非主路径。
2. **两个部署单元起步**：`api-server`（Go，模块化单体）+ `ai-orchestrator`（Python），避免早期微服务税。
3. **一切可替换**：ASR/LLM/TTS/支付/存储均通过适配层隔离，任何供应商故障都有降级路径。
4. **内容与代码同源管理**：课件是带版本的 JSON + 素材，走审核与发布流水线。
5. **合规内建**：儿童数据最小化、默认不留存原始音频、版权元数据强校验。

## 1. 系统全景

```
┌─────────────── 客户端 ───────────────┐
│ Flutter App (iOS/Android)            │
│ Next.js H5（官网 / Web 学习端）        │
│ Next.js Admin（管理后台）              │
└───────────────┬──────────────────────┘
                │ HTTPS / WSS(WebRTC)
        ┌───────▼────────┐
        │  Cloudflare    │  DNS · WAF · 限流 · Turnstile · CDN · R2
        └───────┬────────┘
                │
        ┌───────▼──────────────┐
        │ ingress-nginx (K8s)  │  TLS · 路由 · 灰度
        └───┬──────────┬───────┘
            │          │
   ┌────────▼───┐  ┌───▼─────────────┐
   │ api-server │  │ ai-orchestrator │  ← Python/FastAPI
   │ (Go)       │  │ + agent worker  │
   └──┬───┬───┬─┘  └───┬──────┬──────┘
      │   │   │        │      │
      │   │   └────────┼──────┼──► LiveKit SFU（realtime 节点池）
      │   │            │      │        │
      │   │            │      └──► ASR / LLM / TTS 供应商（适配层）
      │   │            │
      │   └──► Redis  └──► NATS JetStream
      │
      └──► PostgreSQL（主从）   ClickHouse（分析）   R2（媒体）
```

## 2. 客户端层

### 2.1 Flutter App

```
apps/mobile/lib/
  app/            # 路由(go_router)、主题、国际化
  features/
    auth/         # 登录、家长模式
    catalog/      # 课程目录、下载
    session/      # 学习会话、练习渲染、判分
    tutor/        # 实时语音：LiveKit 连接、状态机、打断
    profile/      # 进度、订阅、设置
  core/
    api/          # OpenAPI 生成客户端 + 拦截器（token 刷新）
    db/           # Drift 本地库 + 同步队列
    audio/        # 采集、AEC、播放、码率自适应
    telemetry/    # Sentry + OTel
```

关键点：

- **状态管理**：Riverpod（编译期依赖注入 + 可测试）。
- **离线**：课时包预下载（音频 Opus + JSON），Drift 保存作答与进度，同步队列按 `activity_id` 幂等。
- **语音状态机**：`idle → connecting → listening → thinking → speaking → listening`，打断时取消 TTS 播放并清空待播队列。
- **弱网**：LiveKit 自适应码率；RTT > 300ms 时切 16kbps Opus 并提示。

### 2.2 Next.js H5

- 官网：SSG/ISR + `next-intl` 多语言，落地页按地区/渠道做变体（Cloudflare Workers 分流）。
- Web 学习端：只承载"体验课 + 轻量练习"，重交互引导下载 App；语音用 LiveKit Web SDK。
- 静态资源指纹化，`Cache-Control: public, max-age=31536000, immutable`。

### 2.3 Next.js Admin

- 独立应用与域名（`admin.yiyayo.app`），强制 MFA，独立 OIDC audience。
- 组件：shadcn/ui + TanStack Query/Table；图表用 ECharts。
- 所有写操作走后端审计中间件，前端不做权限判断（仅隐藏入口）。

## 3. 接入层

| 能力 | 实现 |
|---|---|
| DNS / CDN | Cloudflare |
| WAF / DDoS / Bot | Cloudflare 托管规则 + 自定义规则 |
| 注册登录防刷 | Turnstile + 服务端二次校验 |
| AI 接口限流 | Cloudflare Rate Limiting（按 IP + 账号）+ 服务端令牌桶 |
| 边缘灰度 | Cloudflare Workers（按 cookie/header 分流） |
| TLS | cert-manager（DNS-01）+ Cloudflare 代理 |

K8s 入口：`ingress-nginx` → `api-server`（`/v1/*`）、`ai-orchestrator`（`/ai/*`、`/rtc/token`）。WebRTC 媒体不经过 ingress，由 LiveKit 独立 Service（LoadBalancer/UDP）承载。

## 4. 业务服务（api-server）

Go 模块化单体，包边界即未来服务边界：

| 模块 | 职责 | 关键表 |
|---|---|---|
| `identity` | 账号、登录、令牌、监护、设备 | `users`、`identities`、`guardians`、`sessions` |
| `catalog` | 课程/单元/课时/活动、版本、版权 | `courses`、`lessons`、`lesson_versions`、`assets` |
| `learning` | 会话、作答、判分编排、SRS、同步 | `study_sessions`、`attempts`、`review_items` |
| `billing` | 计划、权益、订单、收据、对账 | `plans`、`entitlements`、`orders`、`receipts` |
| `notification` | 站内信、推送、邮件 | `messages`、`push_tokens` |
| `admin` | 后台 BFF、RBAC、审计 | `roles`、`audit_logs` |
| `platform` | 配置、开关、实验、事件出口 | `configs`、`experiments` |

对外契约：OpenAPI 3.1（`packages/contracts/openapi.yaml`），客户端代码生成；内部 gRPC 仅在拆分服务后启用。

## 5. AI 实时链路

### 5.1 拓扑

```
App ──WebRTC(audio)──► LiveKit SFU ──► Agent Worker (Python)
                                          │
              ┌───────────────────────────┼────────────────────────────┐
              ▼                           ▼                            ▼
        Streaming ASR            LLM (stream)                 Streaming TTS
   (FunASR/Whisper/Azure)   (GPT-4o-mini/Qwen/DeepSeek)   (Azure/CosyVoice/ElevenLabs)
```

### 5.2 一轮对话的状态与预算

| 阶段 | 目标 | 备注 |
|---|---|---|
| 端点检测（VAD + 语义） | 300–400 ms | 用户停顿即触发，不等 ASR final |
| ASR 增量识别 | 150 ms | 流式 partial 足够启动 LLM |
| LLM 首 token | ≤ 400 ms | 小模型 + 短上下文 + 前缀缓存 |
| TTS 首包 | ≤ 250 ms | 按句切分，边生成边合成 |
| 网络与播放缓冲 | ≤ 100 ms | jitter buffer 60–120 ms |
| **合计（P95）** | **≤ 1.2 s** | 超出则触发降级 |

### 5.3 教学编排

`ai-orchestrator` 每轮输入：课时目标、当前活动、学习者画像（CEFR、易错点）、最近 6 轮对话、纠错策略。

- **Prompt 分层**：系统人设（固定）+ 课时上下文（模板）+ 学习者状态（动态）+ 安全规则（最高优先级）。
- **纠错策略**：A1–A2 以"复述正确表达"为主；B1+ 以"追问引导自我修正"为主；单轮最多一处纠错。
- **脚本模式**：LLM 超时 3s 时切到课时预设对话树，保证流程可继续。

### 5.4 成本控制

- TTS 按 `(voice, text_hash)` 缓存，命中率目标 > 40%（课程固定句）。
- 简单轮次（如跟读判定）走小模型或规则，不调用大模型。
- 免费用户每日语音分钟数限额；订阅分层。
- 每个会话记录 token/音频秒数，按用户维度出成本报表。

## 6. 数据层

### 6.1 存储分工

| 类型 | 存储 | 保留 |
|---|---|---|
| 事务数据 | PostgreSQL 16（主从 + PgBouncer） | 长期 |
| 会话/限流/缓存 | Redis 7 | TTL ≤ 24h |
| 行为事件 | NATS → ClickHouse | 13 个月（聚合后永久） |
| 媒体 | R2（`media/{course}/{version}/...`） | 随课程版本 |
| 原始录音 | 默认不落盘；开启调试时 R2 加密 7 天 | 7 天 |
| 审计日志 | PostgreSQL 追加表 + 每日导出 R2 WORM | 3 年 |

### 6.2 关键设计

- 大表按 `user_id` hash 分区（`attempts`、`events`），冷热分离。
- 事件 schema 版本化（`event_version`），写入端向后兼容。
- 学习进度以"活动完成事件"为事实源，`progress` 表为物化视图，可重算。

## 7. 内容管线

```
编辑后台 → 课件 JSON 草稿 → 校验(schema + 素材引用 + 版权字段)
        → 审核 → 转码(FFmpeg: Opus/HLS, 图片 AVIF/WebP)
        → 上传 R2(版本前缀) → CDN 预热 → 发布(渠道: 生产/灰度)
```

- 课件 JSON Schema 见 `packages/contracts/lesson.schema.json`（待创建）。
- 发布为不可变版本；客户端按 `lesson_version` 拉取，支持灰度与回滚。
- 版权字段：`source_type`（original/licensed/public_domain/cc）、`license_id`、`territories`、`expires_at`、`attribution`。

## 8. K8s 部署拓扑

| Namespace | 工作负载 | 副本 | 资源（单副本） |
|---|---|---|---|
| `edge` | ingress-nginx | 2 | 0.5c / 512Mi |
| `app` | api-server | 3–12（HPA） | 1c / 1Gi |
| `app` | admin / web（SSR） | 2 | 0.5c / 512Mi |
| `ai` | ai-orchestrator | 2–8（KEDA） | 2c / 2Gi |
| `rtc` | livekit-server | 3（反亲和） | 2c / 2Gi + UDP 端口 |
| `data` | 由托管服务提供（RDS/ElastiCache/MSK 可选） | - | - |
| `ops` | Argo CD、OTel Collector、Grafana、Loki、Tempo | 1–2 | 1c / 1Gi |

- 节点池：`general`（4c16g × 3）、`realtime`（8c16g × 3，网络增强型）。
- 策略：PDB `minAvailable: 1`；`topologySpreadConstraints` 跨 AZ；NetworkPolicy 默认拒绝。
- 资源请求/限制必填，禁止 `latest` 镜像 tag。

## 9. CI/CD 与环境

```
PR: lint → unit → build → Trivy/CodeQL → preview(dev namespace)
main: 镜像推 GHCR(sha tag) → Argo CD 检测 → dev 自动 → staging 自动 → prod 手动
```

- 移动端：GitHub Actions + Fastlane → TestFlight / Play Internal → 分阶段放量。
- 数据库迁移：`golang-migrate`，Argo CD PreSync Job，expand/contract。
- 环境差异仅通过 Kustomize overlay（副本数、域名、供应商 key、限额）。

## 10. 可观测性与 SLO

| SLO | 目标 | 告警 |
|---|---|---|
| API 可用性 | 99.9% | 5xx > 1% 持续 5 min |
| 语音首字延迟 P95 | ≤ 1.2s | 连续 10 min 超阈值 |
| 语音会话失败率 | < 2% | > 5% 持续 10 min |
| 支付成功率 | ≥ 99% | < 97% 持续 15 min |
| App 崩溃率 | < 0.5% | 单版本 > 1% |

Trace 贯穿：客户端 `traceparent` → ingress → api-server → ai-orchestrator → 供应商调用；语音轮次以 `session_id + turn_id` 关联。

## 11. 安全与合规

- 儿童数据：不采集精确位置、通讯录、广告标识符；默认关闭个性化推荐。
- 家长同意：注册时年龄门槛判定 + 监护人验证（邮件/短信）；未同意仅受限体验。
- 数据驻留：global 区（新加坡）与 EU 区分区存储；CN 独立部署（后续）。
- 内容安全：输入/输出双向过滤；风险事件 24h 内人工复核；监护人可查看摘要。
- 供应链：镜像签名 + SBOM + 依赖自动升级（Renovate）。

## 12. 成本估算（MVP，月）

| 项 | 估算 |
|---|---|
| K8s（3× general + 3× realtime） | $900–1,400 |
| PostgreSQL 托管（多可用区） | $250–400 |
| Redis | $80–150 |
| ClickHouse（托管/自建） | $150–300 |
| R2 存储 + 操作 | $20–80（10TB 内） |
| CDN（Cloudflare Pro/Business） | $25–250 |
| ASR/TTS/LLM（1 万 DAU，人均 10 分钟语音） | $1,500–4,000 |
| 观测（Grafana Cloud 或自建） | $0–300 |
| **合计** | **约 $3,000–7,000** |

成本大头是语音推理；控制手段见 5.4。

## 13. 演进路线

1. **MVP（0–6 月）**：模块化单体 + LiveKit 自建 + 单区域。
2. **增长（6–12 月）**：拆出 `learning` 与 `billing` 服务；ClickHouse 独立；引入推荐排序。
3. **多地区（12 月+）**：EU 独立集群（数据驻留）；CN 独立部署与备案。
4. **平台化（18 月+）**：内容开放平台（第三方课件接入）、教师端、B 端培训。
