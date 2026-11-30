---
title: "Architecture & Data Flow"
date: 2026-11-29
weight: 3
chapter: false
pre: " <b> 5.3. </b> "
---

### 1. 2-AZ AWS Deployment Architecture

**BrandTracker** is deployed in **`ap-southeast-1` (Singapore)** as a **containerized Modular Monolith**, cleanly separating the user-facing Web/API service (`web`), the background processing & AI runtime (`worker` + `sentiment` ONNX sidecar), and the resilient crawl failover services (`crawl-primary` / `crawl-backup`).

![BrandTracker 2-AZ AWS Deployment Architecture](/images/5-Workshop/architecture/brandtracker-aws-architecture.png)

> **Source Architecture Files (hand-authored in `draw.io` using official AWS Architecture Icons):** [Download `.drawio` source](../../images/5-Workshop/architecture/brandtracker-aws-deployment.drawio) · [Download `AWS Architecture .xml`](../../images/5-Workshop/architecture/brandtracker-aws-architecture.xml)

---

### 2. Network Segmentation, Identity & Security Boundaries

The **VPC (`10.20.0.0/16`)** spans **2 Availability Zones** across six subnets organized into three isolated tiers:

| Subnet Tier | CIDR (AZ A / AZ B) | Route Table | Hosted Resources | Security Groups & Controls |
| --- | --- | --- | --- | --- |
| **Public Subnets** | `10.20.1.0/24`<br>`10.20.2.0/24` | `0.0.0.0/0 → InternetGateway` | **Application Load Balancer (ALB)**, **NAT Gateway A** (and NAT B in `prod`) | `AlbSecurityGroup`: inbound `TCP 80` (301 redirect → HTTPS) and `TCP 443` (TLS 1.3 + ACM + attached **AWS WAFv2**) |
| **Private App Subnets** | `10.20.11.0/24`<br>`10.20.12.0/24` | `0.0.0.0/0 → NAT Gateway`<br>`S3 Prefix List → S3VpcEndpoint` | **ECS Web**, **ECS Worker (+ ONNX Sentiment)**, **ECS Crawl Primary / Backup**, **EFS Mount Targets** | `EcsSecurityGroup`: inbound `TCP 8080` strictly from `AlbSecurityGroup`.<br>`CrawlSecurityGroup`: inbound `TCP 8091` strictly from `EcsSecurityGroup`.<br>`EfsSecurityGroup`: inbound `TCP 2049` (NFS TLS) strictly from `EcsSecurityGroup`. |
| **Isolated DB Subnets** | `10.20.21.0/24`<br>`10.20.22.0/24` | Local `10.20.0.0/16` only *(zero Internet route)* | **Amazon RDS SQL Server** (`sqlserver-ex` staging / `sqlserver-se` Multi-AZ prod) | `RdsSecurityGroup`: inbound `TCP 1433` strictly from `EcsSecurityGroup`, mandatory TLS (`global-bundle.pem`), `PubliclyAccessible: false`. |

![BrandTracker Network, Identity and Security Boundaries](/images/5-Workshop/architecture/02-network-security.png)

**Additional Defense-in-Depth Controls in `cloudformation-commercial.yaml`:**
- **KMS CMK (`alias/brandtracker-<env>`) with Key Rotation:** Encrypts RDS volumes, S3 `ArtifactsBucket`, EFS `DataProtectionFileSystem`, all 4 secrets in **AWS Secrets Manager**, and the **SNS Alerts Topic**.
- **Amazon EFS Access Point (`UID/GID 1654`):** Both `web` and `worker` containers mount `/app/state/dataprotection` to share the **ASP.NET Data Protection Keyring**, keeping login cookies, CSRF tokens, and encrypted secrets valid across replicas and rolling updates.
- **S3 Gateway VPC Endpoint (`com.amazonaws.ap-southeast-1.s3`):** Routes artifact and snapshot transfers directly over the AWS backbone, eliminating NAT Gateway data-processing fees for S3 traffic.

---

### 3. End-to-End Runtime, Pre-AI Cascade & Evidence Data Flow

Interactive HTTP requests run on `web` (`Jobs__Enabled=false`), while scheduled ingestion, indexing, and AI enrichment run asynchronously on `worker` (`Jobs__Enabled=true`, 2 Hangfire workers + 5 cron schedules):

![BrandTracker Runtime, Crawl Failover and Evidence Pipeline](/images/5-Workshop/architecture/03-runtime-data-flow.png)

1. **Controlled Multi-Platform Ingestion:**
   - Requests pass ownership, Workspace C01/C02 isolation, `Idempotency-Key`, and quota validation.
   - `CrawlGatewayRouter` runs native Playwright/API adapters first and fails over to **Crawl Primary** (`http://crawl-primary.brandtracker.internal:8091/v1/execute`) and **Crawl Backup** resolved via **AWS Cloud Map**, governed by `SourceGovernor` cooldowns and **Fenced Crawl Recovery**.
2. **5-Layer Pre-AI Filter Cascade & Local ONNX INT8 Sidecar (`0 paid tokens`):**
   - **Layer 1 (SignalFilter):** Filters social noise, giveaway/spam comments, and link-only replies while inspecting both the root post (`post.Title + post.Body`) and reply tree.
   - **Layer 2 (Identity & Exclusions):** Matches `BrandIdentityProfile` rules and prunes homonym false positives via `Exclusions`.
   - **Layer 3 (Semantic Deduplication):** Clusters near-duplicate comments (`cosine >= 0.93`) before LLM processing.
   - **Layer 4 (Local ONNX INT8 Sentiment Sidecar `127.0.0.1:5192`):** Scores two-polarity sentiment (`Vietnamese-Sentiment-visobert` + `twitter-roberta`), detects mixed praise/complaint clauses, and classifies **11 ABSA issue archetypes (`PostIssueDiagnostics`)** with **3-Horizon Playbooks**.
3. **Evidence-Grounded AI Synthesis on Amazon Bedrock (`Layer 5`):**
   - High-priority candidates (or human-pinned snapshots from the **2D/3D Evidence Data Lab**) are processed through **Amazon Bedrock Converse API (`global.anthropic.claude-sonnet-4-6`)** (authenticated via `EcsTaskRole` — zero static keys), **Bedrock Guardrails**, and **`Cohere Embed Multilingual v3` (`cohere.embed-multilingual-v3`)** in `ap-southeast-1`.
   - Backend code validates every `EvidenceSpan` back to its canonical `ContentVersion` in SQL Server before surfacing findings.
4. **Actionable Native CRM Handoff:**
   - Operators promote findings via **1-Click "Move to CRM"** into owner-scoped `Case`, `Action`, and `Evidence` records tracked on a **4-stage Kanban board** (`New`, `In Progress`, `Waiting Feedback`, `Resolved`).

---

### 4. CI/CD Delivery, Observability & Recovery Flow

![BrandTracker CI/CD Delivery, Observability and Recovery](/images/5-Workshop/architecture/04-cicd-observability-recovery.png)

- **Pre-Deploy Quality Gates:** Every push to `main` passes offline/UI contracts (`quality-build.yml`) and live SQL Server 2022 integration tests (`sql-regression.yml`) before GitHub Actions assumes a short-lived **IAM OIDC** role, pushes 4 digest-pinned images to **ECR**, and runs **`scripts/ecs_rollout.py`**.
- **Migration-Gated Rollout & Auto-Rollback:** The rollout script registers new task revisions, runs a one-shot `--migrate` Fargate task checking `exitCode == 0`, updates `web` and `worker` services sequentially, and automatically restores previous task definitions upon failure while emitting `ecs-release.json`.
- **Observability & Recovery:** Container logs stream to CloudWatch `/ecs/brandtracker-<env>` (30-day retention). CloudWatch Alarms (ALB `5xx >= 10`, `UnHealthyHostCount >= 1`) and AWS Budgets (`80%` / `100%`) notify **Amazon SNS**, while RDS automated backups/PITR and **AWS CloudTrail** (365-day S3 retention) safeguard operational auditability and disaster recovery.

---

### 5. Service Selection Rationale & Reliability Model (Well-Architected Alignment)

| Layer | Selected AWS Service | Alternatives Considered | Selection Rationale (Cost · HA · Managed Operations) |
| --- | --- | --- | --- |
| **Compute** | **Amazon ECS Fargate** (4 dedicated services) | Self-managed EC2, AWS Lambda | `.NET 10` + **Playwright Chromium** + the loopback **ONNX INT8 sidecar (`127.0.0.1:5192`)** require multi-container `awsvpc` loopback networking and unbounded execution beyond AWS Lambda's 15-minute/package limits, while Fargate avoids EC2 OS patching |
| **Database** | **Amazon RDS SQL Server** (plus **PostgreSQL Multi-AZ** roadmap) | Amazon DynamoDB, SQL on EC2 | Relational ACID workflows across 75 tables (`43` migrations), **SQL Full-Text Search**, and durable **Hangfire SQL outbox** fit RDS with Multi-AZ PITR. Staging uses `db.t3.small` (`$48.78/mo`), with a documented PostgreSQL migration path reducing HA infrastructure costs by **~70%** |
| **AI & Filtering** | **Local ONNX INT8 + Amazon Bedrock (`Claude Sonnet 4.6` + `Cohere Embed v3`)** | Self-hosted GPU EC2 (vLLM/Ollama), external LLM keys | **Serverless Bedrock** eliminates idle GPU compute fees (`$0` at rest) and authenticates via IAM Task Roles without static keys, while the **5-Layer ONNX cascade** drops noise at **0 tokens** prior to LLM invocation |
| **Network & Discovery** | **S3 Gateway VPC Endpoint + AWS Cloud Map** | NAT Gateway for S3, second Internal ALB | **S3 Gateway Endpoint** is free and removes NAT per-GB data fees for artifact transfers. **AWS Cloud Map** (`brandtracker.internal`) enables `crawl-primary`/`crawl-backup` failover without paying for an extra Internal ALB |
| **Storage & Secrets** | **Amazon EFS + S3 (`90d/365d Lifecycle`) + KMS/Secrets Manager** | Single-AZ EBS, `.env` secrets on host | **EFS Access Point** synchronizes ASP.NET Data Protection keys across rolling updates. S3 applies `BlockPublicAccess`, `SSE-KMS (BucketKeyEnabled)`, and **90-day lifecycle expiration** on temporary artifacts |

**Reliability & Scaling Clarification:**
- Fault tolerance is delivered today via **2-AZ ALB**, **Hangfire SQL persistent queues**, **Crawl Primary (AZ A) / Crawl Backup (AZ B)** failover with `SourceGovernor` cooldowns, and automated ECS rollback on failed migrations or health checks.
- Staging intentionally leaves `WebDesiredCount` static (`1` staging / `2` prod) so load spikes cannot unexpectedly drain budget during evaluation. Production traffic scaling can attach `AWS::ApplicationAutoScaling::ScalableTarget` CPU/RequestCount policies alongside a shared Redis backplane for SignalR and rate limiters (tracked directly inside `/admin/cloud`).
- 👉 **Full AWS Pricing Calculator breakdown & cost-optimization strategies:** see **[Section 5.8. Cost Estimation & Optimization](../5.8-cost-optimization/)**.
