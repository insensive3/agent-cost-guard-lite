# Agent Cost Guard Lite（MIT 开源精简版）

> 轻量级、100% 自托管的 OpenAI 兼容多模型代理网关：内置 **三级复杂度动态路由**、跨厂商 Fallback 与 SQLite 本地 Token 记账。

[English README](README.md) · [查看 Enterprise v2.1 Pro 完整生产版 →](https://YOUR_LANDING_URL/)

---

## 5 分钟零成本启动（内置 Mock 上游）

```bash
cp .env.example .env
docker compose up --build -d
```

发送一条自动路由测试请求（`model: "auto"`）：

```bash
curl http://localhost:8080/v1/chat/completions \
  -H "Authorization: Bearer gw-dev-secret-change-me" \
  -H "Content-Type: application/json" \
  -H "X-Task-Id: demo-ticket-01" \
  -d '{
    "model": "auto",
    "messages": [{"role": "user", "content": "将客户工单分类为账单/技术/退款：无法下载发票"}]
  }'
```

查看今日花费统计：

```bash
curl http://localhost:8080/v1/stats \
  -H "Authorization: Bearer gw-dev-secret-change-me"
```

---

## 开源精简版 vs. Enterprise v2.1 Pro 生产部署包（$149 买断源码）

| 核心能力 | Lite 开源版（MIT 免费） | Pro v2.1 生产部署包（$149） |
| :--- | :---: | :---: |
| OpenAI 兼容代理 + 三级复杂度路由 + Fallback | ✅ | ✅ |
| SQLite 本地 Token 记账（`/v1/stats`） | ✅ | ✅ |
| **LLM-as-Judge 异步质量抽检与自动升档熔断** | — | ✅（0 ms 主链路延迟） |
| **高危 Tool-Call 人工审批（HITL）闸门与一次性防重放 Token** | — | ✅ |
| **PostgreSQL 多租户配额表（日/月/RPM + 超额软降级不断服）** | — | ✅ |
| **多模态 PII / AWS 密钥 / JWT 脱敏 + 双语提示词注入拦截** | — | ✅ |
| **原生 Anthropic `/v1/messages` 双向适配 + 连接池 + 配置热缓存** | — | ✅ |
| **Shadow Mode 零风险降本诊断 + 内置 Web 治理与审批控制台** | — | ✅ |
| **40 场景综合压测（47.24% 净降本实测）+ 8/8 自动化单测** | — | ✅ |
| **AWS ECS / GCP Cloud Run Terraform + K8s Helm Chart（HPA/PDB）** | — | ✅ |

👉 **[在线测算团队月度净省 ROI & 获取完整源码 →](https://YOUR_LANDING_URL/)**
