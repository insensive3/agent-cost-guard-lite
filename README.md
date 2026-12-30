# Agent Cost Guard Lite (MIT)

> Lightweight, self-hosted OpenAI-compatible proxy for **3-tier complexity routing**, cross-provider fallback, and local SQLite token accounting.

[简体中文说明 (README.zh-CN.md)](README.zh-CN.md) · [Upgrade to Enterprise v2.1 Pro Kit →](https://YOUR_LANDING_URL/en)

---

## Why Use Agent Cost Guard?

Most AI agent workloads send 60–70% of routine requests (classification, JSON extraction, short Q&A) straight to expensive frontier models. **Agent Cost Guard Lite** gives you a drop-in, zero-SaaS-markup FastAPI gateway you can launch locally in 5 minutes to route requests across `light`, `standard`, and `frontier` tiers while logging every token to SQLite.

## 5-Minute Quickstart (Zero API Cost via Mock Mode)

```bash
cp .env.example .env
docker compose up --build -d
```

Send a test request with `model: "auto"`:

```bash
curl http://localhost:8080/v1/chat/completions \
  -H "Authorization: Bearer gw-dev-secret-change-me" \
  -H "Content-Type: application/json" \
  -H "X-Task-Id: demo-ticket-01" \
  -d '{
    "model": "auto",
    "messages": [{"role": "user", "content": "Classify this ticket: cannot download invoice"}]
  }'
```

Inspect today's token spend:

```bash
curl http://localhost:8080/v1/stats \
  -H "Authorization: Bearer gw-dev-secret-change-me"
```

Run unit tests locally:

```bash
python3 -m unittest discover -s tests -v
```

---

## Open-Core Comparison: Lite (MIT) vs. Enterprise v2.1 Pro Kit

Need production quality guarantees, multi-tenant budgets, PII/secret scrubbing, and destructive tool-call protection? Compare what's included in the full **Enterprise v2.1 Pro Kit ($149 one-time source license)**:

| Capability | Lite (This Repo · Free MIT) | Pro Production Kit v2.1 ($149) |
| :--- | :---: | :---: |
| OpenAI-Compatible Proxy + 3-Tier Complexity Routing | ✅ | ✅ |
| SQLite Local Token Accounting (`/v1/stats`) | ✅ | ✅ |
| Cross-Provider Fallback & Docker Compose Mock Mode | ✅ | ✅ |
| **Async LLM-as-Judge Quality Sampling & Auto-Escalation Circuit Breaker** | — | ✅ (0 ms main-path latency) |
| **High-Risk Tool-Call HITL Approval Gate (`HTTP 202` + SHA-256 One-Time Token)** | — | ✅ |
| **PostgreSQL Multi-Tenant Quota Table** (Daily/Monthly/RPM + Soft Downgrade) | — | ✅ |
| **Multimodal PII / AWS Key / JWT Redaction & Prompt-Injection `403` Shield** | — | ✅ |
| **Native Anthropic `/v1/messages` Adapter + Shared Connection Pool + Hot Reload** | — | ✅ |
| **Zero-Risk Shadow Mode ROI Diagnosis (`/v1/shadow/report`)** | — | ✅ |
| **Built-In Governance & Interactive HITL Approval Console (`/dashboard`)** | — | ✅ |
| **40-Scenario Enterprise Benchmark (47.24% Net Cost Drop) + 8/8 Test Suite** | — | ✅ |
| **AWS ECS Fargate & GCP Cloud Run Terraform + K8s Helm Chart (HPA/PDB)** | — | ✅ |

👉 **[See the Interactive Net ROI Calculator & 40-Scenario Proof →](https://YOUR_LANDING_URL/en)**

## License

MIT License — see [LICENSE](LICENSE).
