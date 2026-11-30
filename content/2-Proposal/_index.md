---
title: "Proposal"
date: 2026-11-27
lastmod: 2026-11-30
weight: 2
chapter: false
pre: " <b> 2. </b> "
---

# BrandTracker
## Evidence-Grounded Social Listening, AI Problem Discovery & Brand Improvement Platform on AWS

> **Source and scope:** This is the shared BrandTracker proposal of team StartUp (FCAJ - FPT - Season 4), included in this individual report from the [team proposal](https://huyplay.github.io/fcaj-workshop/vi/2-proposal/) and its [source documentation](https://github.com/huyplay/fcaj-workshop/tree/main/content/2-Proposal). The architecture, roadmap, budgets and engineering results below describe the team project. My assigned role is AI; individual activities are documented in the [Worklog](../1-worklog/). The team roadmap extends to the official internship end date (December 14, 2026). This individual report covers activities through its submission deadline of November 30, 2026; activities from December 1–14 are outside the current reporting period and will be added only if a later update is required. Future milestones are not claims of completed individual work. Budget estimates and observed Cost Explorer figures are distinguished as in the team documentation; test, deployment and observed billing results are team-reported, not independently verified. Synchronized November 30, 2026 from the [source revision](https://github.com/huyplay/fcaj-workshop/tree/24bf40ab4a893b93b0ff0feac80e25a7ca3a0c14/content/2-Proposal).

### 1. Executive Summary

**BrandTracker** is a cloud-ready platform designed for Vietnamese B2C businesses (retail, F&B, technology services) and personal brands to monitor, analyze, and improve their products and services from public conversations across **5 major social platforms**: **Facebook, TikTok, Reddit, Threads, and YouTube**. Built by team **StartUp** during our OJT internship at **First Cloud AI Journey (FCAJ)** (09/14/2026 – 12/14/2026), the 3-member team consists of **Truong Dan Huy** (Leader / Full-stack – Cloud, Backend, DevOps, Data), **Vuong Quoc Khanh** (Frontend), and **Nguyen Huu Huy Hoang** (AI).

Rather than stopping at superficial sentiment charts, BrandTracker executes a disciplined multi-layer pipeline (**bounded collection → multi-layer noise filtering & evidence labeling → 2D/3D graph screening → evidence-grounded AI problem extraction with verbatim citations & counterevidence → direct handoff to a Native CRM tracking Issue → Action → Resolution**). The target cloud architecture runs on **AWS (Singapore `ap-southeast-1`)** using containerized workloads on **Amazon ECS Fargate**, **Amazon RDS**, **Amazon S3**, and **Amazon Bedrock**, protected by **CloudFront, WAF, IAM, Secrets Manager, and CloudFormation**, offering a cost-effective Single-AZ pilot baseline with a clear path to 2-AZ High Availability.

### 2. Problem Statement

#### What’s the Problem?

- **Fragmented and manual monitoring:** Customer complaints, feature gaps, and service feedback are scattered across Facebook, TikTok, Reddit, Threads, and YouTube. Operations teams resort to manual browsing and spreadsheets, losing valuable time and missing recurring issues.
- **High social noise and lost reply context:** Vietnamese social comments contain heavy spam, ads, teencode, and short contextual replies (*"same here"*, *"tried that, didn't work"*). Stripping parent/thread context causes naive analytics tools to misinterpret intent.
- **Disconnect between listening and action:** Traditional Social Listening tools are expensive, emphasize aggregate mention counts over verifiable verbatim quotes, and lack integrated workflows to convert customer pain points into tracked internal improvement actions.
- **AI hallucination and runaway token costs:** Feeding raw unfiltered comments directly into large language models inflates inference bills, exposes prompts to user-content prompt injection, and produces unsupported claims.

#### The Solution

**BrandTracker** addresses these gaps through an **Evidence-First** engineering architecture:

1. **Controlled Multi-Platform Ingestion:** Native adapters for 5 social platforms paired with resilient fallback gateways (**Agent Reach v1.6.1** and cookie-free **Public Crawl**), enforced by explicit request budgets, page checkpoints/resume, SQL-backed `SourceGovernor` cooldowns, and **Fenced Crawl Recovery**.
2. **Brand Identity & Multi-Layer Quality Filtering:** Owner-scoped `Brand Identity` profiles (canonical names, aliases, disambiguation terms) and versioned `Comment Quality Policies` that route spam, short replies needing parent context, and high-signal problem candidates cleanly.
3. **Interactive Evidence Screening (2D/3D Evidence Data Lab):** Operators explore conversation trees in a self-hosted **2D / WebGL 3D** graph, pin verbatim quotes (`EvidenceSpan`), persist reviewer labels, and freeze approved snapshots before calling AI.
4. **Verified AI Synthesis on Amazon Bedrock:** Hybrid retrieval (**Lexical Full-Text + Vector**), schema-validated extraction, and code-enforced citation verification (`approved anchor citations`) strictly separating *observations*, *counterevidence*, AI-proposed *hypotheses*, and *validation steps*.
5. **Integrated Native CRM & Workspace Isolation:** Promotes 1–20 approved social comments directly into **Brand → Case → Action → Resolution** workflows with immutable source lineage, UUID idempotency, and **Workspace C01/C02** tenant access isolation.

#### Benefits and Return on Investment (ROI)

- **Faster, trustworthy customer insight:** Compresses hours of manual multi-platform review into minutes while preserving verbatim quotes, parent context, and counterevidence for reliable product and operations decisions.
- **Predictable AI & Cloud cost discipline:** Multi-layer filtering, durable `AI Result Reuse`, and tiered Bedrock model routing keep modeled AI spend around **$52.20/month** for 100 workflows/day (3,000/month).
- **Strong ROI and commercialization path:** The Single-AZ pilot infrastructure baseline in `ap-southeast-1` is estimated at **$276.30/month** (~$328.50/month including tiered Bedrock AI), substantially lower than dedicated manual analyst labor or legacy enterprise listening suites. The platform also ships prepaid 30-day package controls (*Explorer 149k VND*, *Founder 399k VND*, *Research Pro 999k VND*) to validate unit economics during pilot rollouts.

### 3. Solution Architecture

BrandTracker is architected as a **Modular Monolith** (ASP.NET Core 10 + EF Core + SQL Server + Hangfire) packaged into containerized services on **Amazon ECS Fargate**—separating **`web` (`:8080`)**, **`worker` (+ ONNX sidecar `:5192`)**, and **`crawl-primary` / `crawl-backup` (`:8091`)** inside private VPC subnets, backed by **Amazon RDS for SQL Server** as the system of record, private **Amazon S3** for media and snapshots, and **Amazon Bedrock** for grounded AI synthesis.

![BrandTracker AWS 2-AZ Deployment Architecture](/images/2-Proposal/brandtracker-aws-architecture.png)

![BrandTracker Runtime Flow, 5-Layer Pre-AI Filter & Evidence Pipeline](/images/2-Proposal/brandtracker-data-evidence-pipeline.png)

#### End-to-End 8-Step Runtime & Evidence Flow (Diagram 2)

1. **Step 1 (`BrandTracker UI → ECS Web :8080`):** Operators interact over HTTPS with cookie authentication, CSRF protection, quota enforcement, and **Workspace (`C01/C02`)** ownership validation.
2. **Step 2 (`ECS Web → ECS Worker`):** Ingestion and analysis requests are enqueued in Hangfire SQL storage so **ECS Worker** (5 cron schedules) executes background pipelines asynchronously.
3. **Step 3 (`ECS Worker → Crawl Router / Cloud Map → Crawl Gateways`):** `CrawlGatewayRouter` tries native adapters first and fails over via **AWS Cloud Map** to **Crawl Primary / Backup (`:8091`)**, reaching public social platforms through NAT Gateways.
4. **Step 4 (`Layers 1–2 Filter → Layer 3 Dedupe → Layer 4 ONNX Sidecar :5192`):** Raw feedback traverses the **5-Layer Pre-AI Cascade (`0 paid tokens`)**—spam/noise & homonym exclusion filters (Layers 1–2), semantic deduplication at `cosine >= 0.93` (Layer 3), and bilingual sentiment + 11 ABSA archetypes on the local **ONNX INT8 sidecar `127.0.0.1:5192`** (Layer 4).
5. **Step 5 (`Layer 4 → Layer 5 Amazon Bedrock`):** Only high-signal candidates proceed to **Amazon Bedrock** (**Converse API `Claude Sonnet 4.6` + Bedrock Guardrails + `Cohere Embed Multilingual v3`** in `ap-southeast-1`) for grounded synthesis.
6. **Step 6 (`Bedrock ↔ Evidence Lab 2D/3D`):** Reviewers inspect candidate spans in **Evidence Lab (2D/3D)**, pin quotes, and rely on backend verification mapping every `EvidenceSpan` back to its canonical `ContentVersion`.
7. **Step 7 (`Evidence Lab → Native Kanban CRM`):** Operators promote verified findings via **1-Click** into **Native Kanban CRM** (*Case → Action → Resolution*).
8. **Step 8 (`Persistence & Media`):** Canonical content, derived AI analytics, and CRM audit tables persist in **RDS SQL Server**, while media and snapshots reside in private **Amazon S3**.

#### AWS Services Used

- **Amazon Route 53 / Cloudflare DNS & AWS Certificate Manager (ACM):** Domain routing (`brandtracker.zill.vn`) and TLS certificate management (`us-east-1` certificate for CloudFront, regional `ap-southeast-1` certificate for ALB).
- **Amazon CloudFront & AWS WAFv2:** Edge static asset caching and web application firewall protection, forwarding authenticated traffic, cookies, and CSRF headers while bypassing cache on `/api` and `/admin`.
- **Application Load Balancer (ALB):** Internet-facing HTTPS entry point across 2 Public Subnets routing to IP-mode ECS Fargate targets with `/health/ready` readiness checks.
- **Amazon VPC, NAT Gateway & VPC Endpoints:** Isolates application and database tiers in Private/DB Subnets across 2 AZs. **S3 Gateway Endpoint** and **Bedrock Runtime Interface Endpoint (PrivateLink)** keep AWS traffic private while per-AZ NAT Gateways handle external social/search egress.
- **Amazon ECS (Fargate), Amazon ECR & AWS Cloud Map:** Stores 4 SHA-256 digest-pinned images (`web`, `worker`, `sentiment`, `crawl-gateway`) in ECR, runs serverless Web, Worker (+ ONNX `:5192`), and Crawl Primary/Backup (`:8091`) tasks with zero EC2 management, and provides private DNS discovery (`brandtracker.internal`) via Cloud Map.
- **Amazon RDS for SQL Server (Multi-AZ) & Amazon EFS:** RDS persists canonical conversations, workspace grants, CRM workflows, derived traces, and Hangfire jobs with automated backups/PITR, while a Regional EFS Access Point (UID/GID 1654) shares the ASP.NET Data Protection keyring across replicas.
- **Amazon S3:** Private storage (Block Public Access enabled) for post images/attachments, compressed artifacts, report snapshots, and audit logs.
- **Amazon Bedrock:** Provides managed LLM inference and embeddings (**Converse API** with `Claude Sonnet 4.6` / `Haiku 4.5`, **Bedrock Guardrails**, and **Cohere Embed Multilingual v3** in `ap-southeast-1`, replacing `Titan v2` which is unavailable in Singapore) with model tiering for structured extraction and synthesis.
- **AWS IAM, Secrets Manager, KMS & CloudTrail:** Least-privilege separation across execution role, task role (temporary ECS Container Credentials), migration principal, and GitHub Actions OIDC deploy role, alongside 4 KMS-encrypted secrets and control-plane auditing.
- **Amazon CloudWatch, Amazon SNS, AWS Budgets & CloudFormation:** Centralized logs, metrics, alarms, SNS operational alerts, cost threshold tracking, and full Infrastructure as Code (`infra/aws/cloudformation-commercial.yaml`).

#### Component Design

- **Web & Admin Presentation Layer:** Unified 5-module workspace (*Brands → Monitor & Collect → Feedback → Analysis → Issues & Actions*), **2D/WebGL 3D Evidence Data Lab**, **Native Kanban CRM**, and **Admin Service Hub** (React 19 + Twenty UI 2.56.0 + live 15-service AWS probe console).
- **API & Auth Layer (`ECS Web :8080` / `TopProblem.Api`):** Cookie/session authentication, CSRF protection, quota enforcement, idempotency keys, and **Workspace C01/C02** tenant boundaries.
- **Ingestion & Failover Layer (`ECS Worker` + `CrawlGatewayRouter` + `Crawl Primary/Backup :8091`):** Hangfire SQL queues (5 cron schedules) combining 5-platform native adapters with **AWS Cloud Map**-discovered HTTP gateways, guarded by `CrawlExecutionLease`, `SourceGovernor` cooldowns, and `Fenced Crawl Recovery`.
- **5-Layer Pre-AI Filter & ONNX Sidecar (`Layers 1–4`):** Executes deterministic **SignalFilter & Brand Exclusions (L1–L2)** → **Semantic Deduplication `cosine >= 0.93` (L3)** → **Local ONNX INT8 Sentiment Sidecar `127.0.0.1:5192`** for two-polarity scoring + **11 ABSA issue archetypes** (L4) at `0 paid tokens`.
- **Evidence-Grounded AI Layer (`Layer 5 · Amazon Bedrock`):** Calls **Bedrock Converse API + Guardrails + Cohere Embed v3**, validates verbatim `EvidenceSpan` anchors against canonical `ContentVersion` records in SQL Server, and logs `Provider Call Journal` accounting.
- **Persistence & Native CRM Layer (`RDS SQL Server` + `Amazon S3` + `CrmService`):** SQL Server stores `Canonical Content`, `Derived Store`, and `CRM Tables`, while S3 manages media/snapshots. CRM tracks *Case → Action → Resolution* with automatic quote hiding when source records are modified, deleted, or revoked.

### 4. Technical Implementation

#### Implementation Phases

The project follows 4 structured engineering phases across the 12-week OJT semester:

1. **Phase 1 — Research, Architecture Decisions & MVP Foundation (Weeks 1–4):** Master AWS fundamentals (IAM, VPC, EC2, S3, RDS, Docker/ECS), study GummySearch and 5 academic papers (CHI 2026, ACL Findings 2026, ACM TOIS 2026), lock **10 ADRs**, and build the 5-platform crawler MVP with Vietnamese/teencode normalization, semantic indexing (307/307 records), and Recall/nDCG evaluation.
2. **Phase 2 — Enterprise Workflows, Native CRM & 3D Data Lab (Weeks 5–8):** Deliver Topic Follow, AI Result Reuse, Vietnamese quality evaluation suite (62 Python tests), **BrandTracker** rebrand, **Native CRM**, **Brand Identity + Collection Snapshots**, **Workspace C01/C02a/C02b** isolation, **2D/WebGL 3D Evidence Data Lab**, and **Source Governor** (792 passing .NET/SQL tests).
3. **Phase 3 — Operations, 2-AZ AWS Architecture & CRM Intake (Weeks 9–10):** Migrate Admin to React 19 + Twenty UI 2.56, ship **Fenced Crawl Recovery** and **Comment Quality Scoring**, integrate **Agent Reach v1.6.1** & **Public Crawl**, close the **Reviewed Feedback → CRM Intake** loop (961 tests), and deliver 2-AZ AWS architecture diagrams, SQL/S3 storage design, and AWS + Bedrock cost modeling.
4. **Phase 4 — Commercial Readiness, ONNX Sidecar, AWS IaC/CI-CD & Staging Deploy (Weeks 11–12):** Complete commercial upgrade (`feat/commercial-v1`), integrate **Local ONNX INT8 Sentiment Sidecar (`127.0.0.1:5192`) + 11 ABSA archetypes**, **AWS CloudFormation** template (0 `cfn-lint` errors for `ap-southeast-1`), 4-repo ECR + automated ECS rollout (`scripts/ecs_rollout.py`), deploy the live `brandtracker-staging` stack (4/4 ECS services + RDS `db.t3.small` + EFS + `ISSUED` ACM cert + Bedrock `Claude Sonnet 4.6` / `Cohere Embed v3`), advance validation to **1,033/1,033 .NET/SQL tests (0 skipped)** + **11/11 ECS rollout tests** (`11/30`), and deliver Workshop documentation.

#### Technical Requirements

- **Backend & Database:** .NET SDK 10, ASP.NET Core Minimal API, Entity Framework Core (43 migrations, 75 tables), SQL Server 2019/2022 (or Amazon RDS for SQL Server with `global-bundle.pem` TLS trust), Hangfire SQL storage.
- **Frontend & UI Testing:** HTML/CSS/Vanilla JS, D3/ECharts/WebGL 3D (Evidence Lab), React 19 + TypeScript + `twenty-ui` 2.56 + esbuild (Admin Dashboard & 15-service AWS Service Hub), Playwright Chromium.
- **AI, Search & Ingestion:** 5-Layer Pre-AI Cascade (`SignalFilter`, `Identity Exclusions`, `Cosine >= 0.93 Dedupe`, **Local ONNX INT8 Sidecar `:5192`**, **Amazon Bedrock Converse + Guardrails + Cohere Embed v3**), Python evaluation suite (62 tests), native social adapters & failover gateways (`crawl-primary` / `crawl-backup` `:8091`).
- **Cloud & DevOps:** 4 multi-stage Dockerfiles (`web`, `worker`, `sentiment`, `crawl-gateway`), AWS CloudFormation (`cfn-lint`), GitHub Actions + OIDC, digest-pinned ECS Fargate deployment with dedicated `--migrate` task, AWS SDK Container Credentials.

### 5. Timeline & Milestones

- **Month 1 (Weeks 1–4 · 09/14 – 10/09/2026):**
  - AWS foundational training, forming team **StartUp** (3 members), attending 3 AWS/FCAJ events (Buildrathon Kickoff 09/26, AWS Cloud & AI Day 09/29, Fireside Chat with Dr. Werner Vogels 10/02).
  - Literature review, 10 ADRs, repository bootstrap (`10/03`), and 5-platform crawler MVP with semantic indexing and CI baseline.
- **Month 2 (Weeks 5–8 · 10/12 – 11/08/2026):**
  - Topic Follow, Vietnamese evaluation suite, FCAJ Bitexco Meetup (10/24).
  - **BrandTracker** rebrand, Native CRM, Brand Identity, Workspace Isolation (C01/C02), 2D/3D Evidence Data Lab, and Source Governor (792 passing .NET/SQL tests).
- **Month 3 (Weeks 9–12 · 11/09 – 11/30/2026, current report cutoff):**
  - React 19 + Twenty UI Admin Dashboard, Fenced Crawl Recovery, Strands Agents & Bedrock AgentCore Workshop (11/14).
  - Agent Reach/Public Crawl integration, Reviewed Feedback → CRM Intake (961 tests), 2-AZ AWS architecture diagrams + Bedrock/S3 modeling, CloudFormation (`cfn-lint` 0 errors), separated `ECS Web`/`ECS Worker` + ONNX INT8 sidecar (`:5192`), live `brandtracker-staging` rollout (`4/4` ECS services, ACM `ISSUED`, Bedrock `Claude Sonnet 4.6` + `Cohere Embed v3`), Release Audit (**974/974 tests**, 11/27) → **1,033/1,033 tests** (`11/30` Run `#46326676302`), and completion of Workshop/OJT report preparation (individual submission not yet confirmed).
- **Post-Internship (Planned Expansion Phase):**
  - AWS staging load-test acceptance (`STG-01`), disaster recovery drill (`DR-01`), blind Vietnamese brand AI benchmark (`AI-01`), migration to **RDS PostgreSQL Multi-AZ** (~70% infrastructure savings), and expanding into **Amazon Bedrock AgentCore** for autonomous brand investigations.

### 6. Budget Estimation

Estimates are derived from official **AWS Price List tariffs for Singapore (`ap-southeast-1`)** at **720 hours/month**, modeled for a pilot workload of **100 searches + 100 AI workflows/day** (On-Demand pricing, excluding Free Tier/credits. Detailed breakdown in `docs/operations/aws-pilot-cost-2026-11-17.json`).

#### AWS Infrastructure Cost Comparison (USD/month, excluding AI)

| Component (`ap-southeast-1`, 720h/month) | Scenario 1: Pilot Express (Single-AZ) | Scenario 2: Production HA (SQL Std Multi-AZ) | Scenario 3: Long-Term Optimized (PostgreSQL Multi-AZ)* |
| --- | ---: | ---: | ---: |
| **ECS Fargate API** (1 vCPU / 4 GiB · 1 / 2 / 2 tasks) | $52.33 | $104.66 | $104.66 |
| **ECS Fargate Crawl Gateway** (0.25 vCPU / 0.5 GiB · 1 / 2 / 2 tasks) | $11.09 | $22.18 | $22.18 |
| **Amazon RDS DB Instance** (`db.t3.medium` Express / `db.m6i.large` Multi-AZ / `db.t4g.medium` PG Multi-AZ) | $74.88 | $1,530.72 | $146.16 |
| **RDS Storage** (50 GiB gp3) | $6.90 | $13.80 | $15.00 |
| **ALB + LCU allowance + Public IPv4** | $31.10 | $31.10 | $31.10 |
| **NAT Gateway + EIP + Data allowance** (1 / 2 / 2 AZs) | $50.00 | $100.00 | $100.00 |
| **VPC Interface Endpoints** (0 / 10 / 10 endpoint-AZs) | $0.00 | $93.60 | $93.60 |
| **Supporting Services & Low Data Transfer** (CloudFront, WAF, Route 53, ECR, S3, EFS, CloudWatch, Secrets/KMS, Backup) | $50.00 | $65.00 | $65.00 |
| **Total Infrastructure / Month** | **$276.30** | **$1,961.06** | **$577.70** |
| **Average Infrastructure / Day** | **$9.21** | **$65.37** | **$19.26** |

*\*Scenario 3 represents the post-migration architecture from SQL Server to RDS PostgreSQL, cutting infrastructure cost by ~70% compared to SQL Server Standard Multi-AZ while preserving full 2-AZ High Availability.*

#### Amazon Bedrock AI Cost Estimate (100 workflows/day × 30 days = 90M input + 18M output tokens/month)

| Model Tiering Strategy (Standard Global Cross-Region) | Input / 1M tokens | Output / 1M tokens | Estimated AI Cost / Month |
| --- | ---: | ---: | ---: |
| Claude Haiku 5.5 (100% workload) | $0.10 | $0.50 | $18.00 |
| **Recommended Tiering: 90% Haiku 5.5 + 10% Sonnet 5.5** | — | — | **$52.20** |
| Claude Sonnet 5.5 (100% workload) | $2.00 | $10.00 | $360.00 |

*\*Reconciliation against Live `brandtracker-staging` (`11/29–11/30`):*
- *The tables above reflect the `11/17/2026` AWS Price List baseline (merged API `1 vCPU / 4 GiB` + 1 Gateway `0.25 vCPU / 0.5 GiB`, `db.t3.medium 50 GiB`, and `Haiku 5.5 / Sonnet 5.5` reference tariffs). On the live `ap-southeast-1` `brandtracker-staging` stack defined in `infra/aws/cloudformation-commercial.yaml`, RDS steps down to **`db.t3.small 30 GiB`** (`$48.78/mo`), runtime AI defaults to **`global.anthropic.claude-sonnet-4-6`** + **`cohere.embed-multilingual-v3`**, and the 4 separated ECS Fargate services (`web 0.5/1G`, `worker+sentiment 2/4G`, `crawl-primary 1/2G`, `crawl-backup 1/2G` = `$199.65/mo`) plus 1 NAT Gateway, ALB, and WAFv2 consume **`~$330/mo`** if run 24/7 (`$4.40` measured over ~10–11h on `11/29`, `$0` Net after AWS Free Tier Credit). Under intermittent testing (~3–7 days/month) or lightweight non-NAT/single-crawl dev topologies, actual test spend drops to **`~$30 – $85/month`**.*

#### Total Pilot Budget Summary

- **Recommended Pilot Baseline (Pilot Express Infra + Tiered Bedrock AI):** modeled baseline **~$328.50/month** (**~$3,942/12 months**), with a flexible planned budget range of **$310 – $450/month** (**$3,720 – $5,400/12 months**).
- **Exclusions:** Taxes, domain registration, paid AWS Support plans, and third-party paid social API subscriptions (if added beyond public sources).

### 7. Risk Assessment

#### Risk Matrix

| Risk | Impact | Probability |
| --- | --- | --- |
| Social platforms impose CAPTCHAs, HTTP 429 rate limits, or login walls reducing crawl coverage | High | High |
| Cloud/AI token cost spikes or exceeding the 10 GB SQL Server Express database cap | High | Medium |
| AI hallucination or prompt injection embedded inside untrusted social comments | High | Medium |
| Failed deployment/DB migration or cross-workspace data exposure | High | Low |

#### Mitigation Strategies

- **Social Data Access:** Enforce durable SQL `SourceGovernor` cooldowns, strict request budgets, page checkpoints/resume, fallback gateways (**Agent Reach** + **Public Crawl**), and honest `Partial` coverage reporting.
- **Cloud & AI Spend:** Enable `AI Result Reuse`, tiered Haiku/Sonnet routing, `Provider Call Journal` telemetry, **AWS Budgets** & CloudWatch Alarms, and a planned PostgreSQL migration path before approaching SQL Express limits.
- **AI Fidelity & Security:** Validate verbatim `EvidenceSpan` offsets in application code, require human-approved snapshots in the **Evidence Data Lab**, and isolate social text strictly as untrusted data to block prompt injection.
- **Infrastructure & Isolation:** Maintain **1,033 automated .NET/SQL tests** and 0 `cfn-lint` errors, enforce **Workspace C01/C02** boundaries, authenticate AWS calls via temporary **ECS Task Role Container Credentials**, and mandate HTTPS + CSRF + **AWS Secrets Manager**.

#### Contingency Plans

- **When automated social crawlers are throttled:** Gracefully halt in `Partial` state while preserving collected pages, allowing operators to import curated URLs (TXT/Excel) manually or resume after cooldown.
- **When a release or schema migration fails:** `scripts/ecs_rollout.py` runs an isolated `--migrate` Fargate task before updating services and automatically rolls back to the previous stable task definition revision upon failure.
- **When severe data corruption occurs:** Isolate write traffic, restore RDS from automated snapshots/PITR alongside the EFS keyring into a fresh instance, reconcile grants and deletions before cutover. Both AI synthesis and checkout remain disabled by default until staging gates (`STG-01`, `DR-01`, `AI-01`) pass.

### 8. Expected Outcomes

#### Technical Improvements

- Delivered a cohesive end-to-end **BrandTracker** platform across 5 social networks (Facebook, TikTok, Reddit, Threads, YouTube), unifying **Collection → Multi-Layer Filtering → 2D/3D Evidence Screening → Evidence-Grounded AI Analysis → Native CRM Issue/Action/Resolution Tracking**.
- Achieved rigorous engineering quality verified by **1,033/1,033 passing .NET/SQL Integration tests (0 skipped)** (up from 974/974 in the 11/27 Release Audit), **UI Surfaces / Motion / Astryx QC passes**, **62 Python evaluation + 15 Bridge tests**, **11/11 ECS rollout/rollback tests**, **0 NuGet/npm advisories**, and a validated 2-AZ **AWS CloudFormation** template (**0 `cfn-lint` errors** for `ap-southeast-1`).

#### Long-Term Value

- Establishes a structured, auditable voice-of-customer data foundation helping Vietnamese B2C enterprises continuously improve products and services while serving as a benchmark dataset for Vietnamese NLP/AI evaluation.
- Provides a clean, extensible AWS cloud architecture ready for staging rollout, **Amazon S3 artifact storage**, **RDS PostgreSQL Multi-AZ** cost optimization, **Amazon Bedrock Converse**, and future agentic expansion using **Strands Agents SDK & Amazon Bedrock AgentCore**.
