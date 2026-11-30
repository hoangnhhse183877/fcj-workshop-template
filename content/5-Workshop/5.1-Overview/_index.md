---
title: "Workshop Overview"
date: 2026-11-29
weight: 1
chapter: false
pre: " <b> 5.1. </b> "
---

### 1. Problem Statement & BrandTracker Platform

**BrandTracker** is an Evidence-Grounded Social Listening and Brand Issue Resolution CRM platform developed by team **StartUp** (FCAJ Season 4). It helps Vietnamese B2C enterprises and personal brands:
- **Collect public conversations** across 5 social platforms (**YouTube, Reddit, TikTok, Facebook, Threads**) using native browser/API adapters backed by resilient fallback gateways (**Agent Reach v1.6.1** & **Public Crawl**).
- **Filter social noise & score local sentiment at zero paid LLM cost (0 tokens)** via a **5-Layer Pre-AI Filter Cascade** and a quantized **ONNX INT8 sidecar** (`Vietnamese-Sentiment-visobert` + `twitter-roberta`), splitting mixed praise/complaint clauses and deduplicating near-identical comments.
- **Extract issues, verbatim quotes & counterevidence** powered by **Amazon Bedrock Converse API (`Claude Sonnet 4.6`)**, **Bedrock Guardrails**, and **Cohere Embed Multilingual v3** (`cohere.embed-multilingual-v3` in `ap-southeast-1`), ensuring every finding maps to verifiable `EvidenceSpan` offsets and a 3-horizon remediation playbook.
- **Drive execution via Native CRM** (`Brand → Case → Action → Evidence → Resolution` in Table and 4-Stage Kanban views) alongside a **Metronic v9.5.0 Admin Portal** featuring a **15-Service AWS Control Hub (`/admin/cloud`)**.

---

### 2. Workshop Technical Objectives

By completing this workshop, you will build and operate a production-grade **Full-stack + AI + Multi-Platform Crawler** workload on AWS covering four engineering pillars:

1. **2-AZ Network Isolation:** Provision a `10.20.0.0/16` VPC split across three subnet tiers (**Public**, **Private App**, and **Isolated Private DB** with no default Internet route), paired with an **S3 Gateway VPC Endpoint** to keep artifact traffic off NAT Gateways.
2. **4 Specialized Containers on Amazon ECS Fargate:**
   - `brandtracker-web`: ASP.NET Core 10 Minimal API + Web Product (`Metronic v8.2.0`) + Admin Portal (`Metronic v9.5.0`) + official **AWS RDS Global CA bundle** (`global-bundle.pem`).
   - `brandtracker-worker`: Hangfire SQL Background Server + Playwright Chromium + isolated Python venvs + **ONNX INT8** sentiment sidecar.
   - `brandtracker-sentiment`: Local Python FastAPI inference sidecar running Dynamic INT8 quantized models on loopback `127.0.0.1:5192`.
   - `brandtracker-crawl-gateway`: Agent Reach HTTP gateway (`:8091`) deployed as **Crawl Primary (AZ A)** and **Crawl Backup (AZ B)** resolved via **AWS Cloud Map** (`brandtracker.internal`).
3. **Zero-Static-Key Security:** Authenticate AWS SDK calls via temporary **ECS Task Role Container Credentials**, generate 40-character secrets in **AWS Secrets Manager**, encrypt RDS/S3/EFS/Secrets/SNS with a **KMS CMK**, share ASP.NET Data Protection keys on **Amazon EFS Access Point** (`UID/GID 1654`), and enforce **AWS WAFv2 + ALB TLS 1.3**.
4. **Zero-Downtime CI/CD with Migration Gate & Auto-Rollback:** Automate builds via **GitHub Actions OIDC**, pin immutable SHA-256 image digests, run a dedicated one-shot `--migrate` Fargate task before service updates, and roll back automatically (`scripts/ecs_rollout.py`) on failure.

---

### 3. Summary of 15 AWS & Platform Services

| Pillar | Services / Components | Role in BrandTracker |
| --- | --- | --- |
| **Edge & Security** | Route 53 / Cloudflare, ACM, CloudFront, AWS WAFv2, ALB | TLS termination (`brandtracker.zill.vn`), WAF Managed Rules, 1,500 req/5-min rate limit, HTTPS → HTTP `:8080` |
| **Identity & Audit** | AWS IAM, KMS CMK, Secrets Manager, AWS CloudTrail | Least-privilege Task/Execution roles, CMK encryption at rest, secret rotation/injection, 365-day CloudTrail logging |
| **Compute & Discovery** | Amazon ECR, Amazon ECS Fargate, AWS Cloud Map | 4 ECR repositories, 4 ECS services (Web, Worker+Sentiment, Crawl Primary/Backup), private `brandtracker.internal` DNS |
| **Database & Storage** | Amazon RDS SQL Server, Amazon S3, S3 VPC Endpoint, Amazon EFS | RDS (`sqlserver-ex` staging / `sqlserver-se` Multi-AZ prod), Private S3 artifacts, shared EFS keyring |
| **AI & Messaging** | Amazon Bedrock, Amazon SES v2, Amazon SNS, CloudWatch, AWS Budgets | Bedrock Converse (`Claude Sonnet 4.6`) + `Cohere Embed v3`, transactional email, SNS operational alerts, Logs/Alarms & 80%/100% cost budgets |
