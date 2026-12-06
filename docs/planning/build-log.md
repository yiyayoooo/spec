# 构建日志

记录每个迭代实际交付了什么、怎么验证、下一步做什么。规划文档保持目标不变，这里记录执行。

## v0.1 — 可走通的 Web 演示（2026-12-06）

范围：落地页、定级、12 节课、四类活动判分、结算、脚本 AI 陪练、订阅、后台。

验证：`next build` 通过；API 冒烟；浏览器走通定级 → 学习 → 判分 → 陪练 → 订阅 → 后台。

## v0.2 — 账号与留存闭环（2026-12-06）

范围：

- 邮箱注册/登录（scrypt 加盐）、30 天 token、游客模式、游客绑定邮箱保留进度。
- 每日 3 任务（完成 1 课 / 10 次作答 / 1 轮 AI），任务奖励 XP 每日只发一次。
- 连续天数 + 冻结卡（每周最多用 1 张，漏学一天不归零）。
- 周榜：按自然周汇总 XP，区域隔离，展示我的排名。
- 模考：按轨道抽 8 道客观题，15 分钟计时，交卷判分 + 逐题解析。
- 语音：浏览器 Web Speech API 语音输入（陪练、复述），AI 回复朗读，不支持时自动隐藏。
- 后台：注册/游客拆分、今日活跃、模考次数。
- 工程：pytest 8 例、Dockerfile、docker-compose。

验证：`pytest -q` 8 passed；`next build` 12 条路由；浏览器实测每日任务、模考、游客升级、周榜、后台。

已知缺口：SQLite；无邮箱验证/找回密码/限流；AI 仍是脚本；语音依赖 Chrome/Edge；支付为模拟；Docker 未在沙箱实跑。

## v1.0 — 账号硬化、内容后台与 LLM 陪练（2026-12-06）

范围：

- 数据层：SQLite / PostgreSQL 双 dialect，`DATABASE_URL` 切换；`scripts/migrate_sqlite_to_pg.py` 迁移旧数据并重置序列。
- 账号：邮箱验证 token、忘记密码 / 重置、修改密码、退出其他设备；登录/验证接口内存滑动窗口限流；管理员角色与种子账号。
- 内容后台：课程 CRUD、草稿/发布、公开目录只返回已发布课程；`/admin/content` 编辑器（JSON 活动、学习目标、轨道/排序）。
- LLM 陪练：OpenAI 兼容 `chat/completions` 适配器，三角色 prompt，返回 `source=llm|script`；未配置或超时/异常自动降级脚本。
- 部署：`docker-compose.yml` 增加 Postgres 与健康检查；演示环境已从 SQLite 迁到本地 PostgreSQL。
- 前端：`/account`（验证状态、会话、改密）、`/reset`（忘记密码/重置/验证三合一）、`/admin/content`；导航与登录页接入。

验证：

- `pytest -q` 20 passed，SQLite 与 PostgreSQL 各跑一遍。
- `next build` 通过，新增 `/account`、`/reset`、`/admin/content`。
- 浏览器实测：发送验证 → 验证成功（账户显示“已验证”）、管理员登录 → 课程列表 12 节 → 编辑保存成功、演示用户重新登录。
- 演示数据迁移：7 用户 / 12 课程 / 1 模考 / 5 条每日活动保留。

已知缺口：邮件仍是 dev token 返回；限流是单实例内存；LLM 默认未配置；Docker 镜像未在沙箱实跑；语音仍依赖浏览器。

## v1.1 — 语音链路第一段：ASR/TTS 适配器与 POC（2026-12-06）

范围：

- 后端 `voice.py`：OpenAI 兼容 `audio/transcriptions` 与 `audio/speech`，未配置/超时/异常返回 `None`。
- 接口：`/api/voice/status`、`/api/voice/transcribe`（base64 音频，8 MB 上限）、`/api/voice/tts`（400 字上限），返回 `latency_ms` 与 `source`。
- 前端 `/voice`：录音 → ASR → 陪练 → TTS，展示最近 5 轮 ASR / 对话 / TTS / 总计延迟；服务端未配置时自动退回浏览器识别与朗读。
- 配置：`VOICE_ASR_*`、`VOICE_TTS_*` 写入 `.env.example` 与 compose；README/AGENTS/契约同步。
- 测试：新增 3 例（状态、成功链路、错误与降级），共 23 例。

验证：

- `pytest -q` 23 passed，SQLite 与 PostgreSQL 各一遍。
- `next build` 通过，新增 `/voice`。
- 浏览器实测：打开 `/voice` 自动开始 Alex 对话，文字发送成功，延迟表记录 0 / 33 / 浏览器 / 33 ms。
- 服务端 ASR/TTS 当前未配置，POC 走浏览器语音；provider 路径由本地 stub 服务测试覆盖。

已知缺口：未部署真实 ASR/TTS 模型，未接 LiveKit 实时流；浏览器语音依赖 Chrome/Edge；首字延迟目标（<1.5s）待真实模型压测。

## v1.2 — 本地语音运行时（2026-12-06）

范围：

- 新增 `services/voice-local`：faster-whisper（默认 `tiny.en`，CPU int8）做 ASR，edge-tts 做 TTS，暴露 OpenAI 兼容 `audio/transcriptions` / `audio/speech`。
- 音频用 PyAV 自行解码为 16 kHz 单声道，绕开 faster-whisper 的文件解码路径；首次转写下载模型（约 75 MB）。
- `scripts/voice-local.sh` 启动在 `127.0.0.1:12002`；API 通过 `VOICE_ASR_*` / `VOICE_TTS_*` 指向它。
- 文档补充本地语音安装、环境变量与 curl 冒烟测试；版本升到 1.2.0。

验证：

- 本地服务：TTS 0.99s / 21 KB；同一段音频 ASR 0.91s，转写文本完全一致。
- 经 API：TTS 497 ms、ASR 364 ms，TTS→ASR 往返 887 ms。
- 浏览器 `/voice`：状态显示服务端 `whisper-tiny.en` / `edge-tts`；一轮对话 TTS 709 ms，总计 812 ms。
- `pytest -q` 23 passed（SQLite 与 PostgreSQL）。

已知缺口：edge-tts 依赖微软在线服务；`tiny.en` 只覆盖英文；仍是 HTTP 整段请求，没有流式与 LiveKit；未做并发与长音频压测。

## 接下来 6 周

| 周 | 目标 | 退出标准 |
|---|---|---|
| 1 | 数据与账号硬化：PostgreSQL、迁移脚本、邮箱验证码、找回密码、登录限流 | 本地 Postgres 跑通全部 pytest；账号流程有风控 |
| 2 | 内容与运营：课程/题目后台 CRUD、审核状态、灰度发布 | 运营可不开代码加课、改题、下线 |
| 3 | LLM 陪练：Qwen2.5（vLLM）适配器、prompt 版本、降级到脚本、成本上限 | 同一套评测集上比脚本更自然，失败自动降级 |
| 4 | 语音 POC：LiveKit + SenseVoice + CosyVoice2，先跑「复试自我介绍」场景 | 端到端首字延迟 < 1.5s，断网可回退文字 |
| 5 | Flutter App 骨架：登录、学习、陪练三页复用现有 API | iOS/Android 真机跑通主流程 |
| 6 | 商业化：IAP / 微信支付沙箱、订阅对账、退款；小程序体验课 | 沙箱下单 → 权益生效 → 对账一致 |

## 风险与对策

| 风险 | 对策 |
|---|---|
| 语音延迟与成本 | 先做单场景 POC，设延迟预算；TTS 缓存常用句；按计划限流 |
| LLM 输出不稳定 | prompt 版本化 + 评测集 + 规则兜底；先只开放纠错与追问 |
| 内容版权 | 只做原创改写与授权内容；上线前逐条标注来源 |
| 合规 | 未成年人模式、隐私政策、数据出境评估在正式版前完成 |
