---
title: "Cost Estimation & Optimization"
date: 2026-11-30
weight: 8
chapter: false
pre: " <b> 5.8. </b> "
---

### 1. AWS Pricing Calculator Input Parameters (`ap-southeast-1`)

All figures below use official **AWS Singapore (`ap-southeast-1`)** On-Demand rates for a **720-hour month**, modeled around a pilot workload of **100 collection runs + 100 AI workflows/day**.

> **Reproduce in [AWS Pricing Calculator (`https://calculator.aws/`)](https://calculator.aws/):** Open AWS Pricing Calculator, select Region **`Asia Pacific (Singapore) / ap-southeast-1`**, and enter the exact component dimensions below to export a shareable estimate link for either `Staging Pilot` or `Production 2-AZ`. *(Our team will attach the saved Calculator share URL once exported, and all tariff rates match verified AWS Price List & Cost Explorer telemetry).*

| Service in `calculator.aws` | `brandtracker-staging` Inputs (Live Stack) | `prod` Inputs (2-AZ HA SQL Standard) | Staging 24/7 (`USD/mo`) | Intermittent Test (~3–7 days/mo) |
| --- | --- | --- | ---: | ---: |
| **Amazon ECS Fargate** (`4 services`) | `web`: 0.5 vCPU / 1 GiB (`$22.18`)<br>`worker+sentiment`: 2 vCPU / 4 GiB (`$88.73`)<br>`crawl-primary`: 1 vCPU / 2 GiB (`$44.37`)<br>`crawl-backup`: 1 vCPU / 2 GiB (`$44.37`) | 2 tasks `web`/`worker` + 2 tasks `crawl` across 2 AZs | **199.65** | ~10 – 45 |
| **Amazon RDS for SQL Server** | **SQL Server Express**, `db.t3.small` Single-AZ (`$44.64`) + `30 GiB gp3` (`$4.14`) | **SQL Server Standard Multi-AZ**, `db.m6i.large` + `100 GiB gp3` | **48.78** | ~5 – 15 |
| **VPC NAT Gateway + Elastic IP** | 1 NAT Gateway AZ A (`$42.48`) + 1 EIP (`$3.60`) | 2 NAT Gateways (AZ A + AZ B) + Data allowance | **46.08** | ~5 – 12 |
| **Application Load Balancer & IPv4** | 1 ALB (`$18.14`) + 2 Public IPv4 (`$7.20`) | 1 ALB + higher LCU + optional CloudFront | **25.34** | ~3 – 8 |
| **Security & Observability** | **AWS WAFv2** WebACL + 2 managed groups (`$7.00`), **4 Secrets** (`$1.60`), **KMS CMK** (`$1.00`), S3/ECR/Logs (`~$0.50`) | + CloudTrail, VPC Interface Endpoints (`$93.60`), EFS Backup | **10.10** | ~5 – 10 |
| **Amazon Bedrock** *(Pay-per-token)* | `global.anthropic.claude-sonnet-4-6` / `haiku-4-5` + `cohere.embed-multilingual-v3` | Tiered **90% Haiku + 10% Sonnet** (~`$52.20`) | *Usage-based* | ~0 – 5 |
| **Total Infrastructure (Gross before Credits)** | Always-on 720h (`$11.00/day`) | Multi-AZ SQL Server Standard | **329.95 USD** | **~30 – 85 USD** |

---

### 2. Observed Real-Account Billing from AWS Cost Explorer

| Billing Period (`ap-southeast-1`) | Environment Activity | Gross Cost (Before Credits) | Net Payable (After `$100` Free Tier Credit) |
| --- | --- | ---: | ---: |
| **September 2026** | Initial RDS test & Claude Haiku 4.5 probe | `$0.0939` (`RDS $0.0920`, `Bedrock $0.0015`) | **`$0.00`** |
| **October 2026** | Local development & offline CI | `$0.0000` | **`$0.00`** |
| **November 2026** *(11/29 · ~10–11h)* | Live **`brandtracker-staging`** (`4/4` ECS tasks + RDS + NAT + ALB + WAF) | **`$4.4013`** (`ECS $2.46`, `RDS $0.68`, `NAT $0.66`, `ELB $0.28`, `IPv4 $0.15`, `WAF $0.11`, `Secrets/KMS/ECR/S3 $0.07`) | **`$0.00`** *(covered by `$100` Free Tier Credit)* |

**Why Test Runs Cost ~$30 or ~$85 Instead of ~$330/mo:**
- **~$30/mo (Single):** Running only the single `web` Fargate task (`0.5 vCPU / 1 GiB = $22.18/mo`) with minimal storage, or running the full staging stack for **~3 demo days/month** (`3 × $11.00 ≈ $33`).
- **~$80–85/mo:** The fixed idle infrastructure baseline (`$85.66/mo` for 1 NAT Gateway + ALB + 2 IPv4 + WAF + KMS + Secrets + RDS disk) when all ECS services are scaled to `0` and RDS is stopped, or running the full stack **~7–7.5 days/month** (`7.5 × $11.00 ≈ $82.49`).
- **~$330/mo (`$329.95`):** Leaving all 4 ECS Fargate services + RDS + NAT + ALB + WAF online **24/7 for 720 hours**.

---

### 3. Cost Optimization Strategies Implemented in BrandTracker

1. **5-Layer Pre-AI Cascade + ONNX INT8 Sidecar (`0 paid LLM tokens`):** Prunes spam, homonyms, and semantic duplicates (`cosine >= 0.93`) inside `sentiment` (`127.0.0.1:5192`) and applies **`AI Result Reuse`** before ever invoking Amazon Bedrock.
2. **S3 Lifecycle Policies & S3 Bucket Keys (`cloudformation-commercial.yaml`):**
   - Rule **`ExpireTemporaryArtifacts`** (`lines 327–331`) automatically expires temporary crawl/export artifacts on `ArtifactsBucket` after **90 days**.
   - Rule **`ExpireOldAuditLogs`** (`lines 1117–1121`) expires CloudTrail audit logs after **365 days**, paired with `BucketKeyEnabled: true` to cut KMS API charges by up to 99%.
3. **Zero-Cost S3 Gateway VPC Endpoint (`$0/hour`):** Keeps private S3 traffic on the AWS backbone instead of paying `$0.045/GB` NAT Gateway data processing.
4. **Serverless Pay-Per-Token AI & AWS Cloud Map:** Eliminates idle GPU EC2 expenses via serverless **Amazon Bedrock**, and replaces a second Internal ALB with **AWS Cloud Map** (`brandtracker.internal`) DNS discovery.
5. **AWS Free Tier Credit & AWS Budgets Alerts (`80%` / `100%`):** Tracks `$100` OJT credits alongside `AWS::Budgets::Budget` SNS notifications, separates low-cost `staging` (`db.t3.small`, `EnableCloudFront=false`) from `prod`, and scales ECS `DesiredCount` to `0` between testing sessions.
6. **Long-Term HA Optimization (~70% Infrastructure Reduction):** Migrating EF Core + Hangfire from **RDS SQL Server Standard Multi-AZ** (`$1,961.06/mo`) to **RDS PostgreSQL Multi-AZ** (`$577.70/mo`) preserves full 2-AZ resilience while reducing infrastructure spend by **~70%**.
