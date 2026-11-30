---
title: "Workshop"
date: 2026-11-29
lastmod: 2026-11-30
weight: 5
chapter: false
pre: " <b> 5. </b> "
---

# Deploying BrandTracker on AWS Cloud (2-AZ VPC, ECS Fargate, RDS SQL Server, S3, Amazon Bedrock & OIDC CI/CD)

This technical workshop documents the complete end-to-end engineering workflow to containerize, provision via **AWS CloudFormation**, deploy on **Amazon ECS Fargate** (Web, Worker + ONNX INT8 Sentiment Sidecar, and Crawl Primary/Backup), integrate **Amazon RDS for SQL Server**, **Amazon S3**, **Amazon EFS**, and **Amazon Bedrock**, monitor via **CloudWatch / SNS / AWS Budgets / CloudTrail**, and automate zero-downtime releases through **GitHub Actions OIDC** for **BrandTracker** in AWS Singapore (`ap-southeast-1`).

> **Source and scope of contribution:** This is the shared BrandTracker workshop of the StartUp team (FCAJ - FPT - Season 4), included in this individual report from the [team workshop](https://huyplay.github.io/fcaj-workshop/vi/5-workshop/) and its [documentation source](https://github.com/huyplay/fcaj-workshop/tree/main/content/5-Workshop). Deployment instructions, test results and evidence are shared team results, not a claim that I individually implemented the entire infrastructure. My individual AI-focused work is described in the [Worklog](../1-worklog/).

> **Update on November 30, 2026:** Synchronized with the [latest team revision](https://github.com/huyplay/fcaj-workshop/tree/24bf40ab4a893b93b0ff0feac80e25a7ca3a0c14/content/5-Workshop), including sections 5.8 and 5.9. The team reports Claude Sonnet 4.6 and Cohere Embed Multilingual v3 for the Singapore staging deployment; the Titan V2 screenshot in section 5.5 is earlier probe evidence. Budget estimates and observed team billing are distinguished in the updated Proposal and section 5.8. These deployment, model, test and billing figures are team-reported, not independently verified.

### Workshop Contents (9 Comprehensive Sections)

1. **[5.1. Workshop Overview](5.1-overview/)** — Real-world problem statement, technical objectives, scope across 15 AWS services, and **BrandTracker** components.
2. **[5.2. Prerequisites](5.2-prerequisite/)** — AWS account (`ap-southeast-1`), DNS/Cloudflare (`zill.vn`), local toolchain (AWS CLI v2, Docker Desktop, .NET 10, Python, `cfn-lint`), strict Least-Privilege separation (`EcsTaskRole` vs Deployer), and Amazon Bedrock / SES enablement.
3. **[5.3. Detailed Architecture, Rationale & Data Flow](5.3-architecture/)** — 2-AZ VPC networking (`10.20.0.0/16`), security boundaries, multi-gateway ingestion → 5-layer Pre-AI cascade (ONNX INT8, 0 paid tokens) → Amazon Bedrock Converse → Native CRM, plus Service Selection Rationale and Reliability notes.
4. **[5.4. Step-by-Step Implementation Lab Guide](5.4-implementation/)**
   - **[5.4.1. ACM SSL Certificate, Bedrock/SES & 4 Amazon ECR Images](5.4-implementation/5.4.1-ecr-acm-bedrock/)**
   - **[5.4.2. cfn-lint Validation & 2-AZ CloudFormation Stack Deployment](5.4-implementation/5.4.2-cloudformation-stack/)**
   - **[5.4.3. SQL Server Migration (`--migrate`), Bootstrap Admin & ECS Scale-Up](5.4-implementation/5.4.3-migration-bootstrap/)**
   - **[5.4.4. Cloudflare DNS/Proxy, Admin Cloud Hub (`/admin/cloud`) & GitHub OIDC](5.4-implementation/5.4.4-dns-adminhub-cicd/)**
5. **[5.5. Testing & Validation](5.5-testing-validation/)** — ALB Target Health, live `cURL` API & negative/error checks (`200` / `401` / `400` / `429`), RDS database verification, CloudWatch Logs & Alarms, SNS & AWS Budgets, Bedrock Live Probe, 5-Layer Simulator, and automated test suites.
6. **[5.6. Resource Clean-Up](5.6-cleanup/)** — Ordered teardown sequence to avoid dependency locks or orphaned bills (emptying S3 buckets, deleting the CloudFormation stack and retained RDS/EFS/KMS resources, removing ECR repos, DNS records, ACM certificates, plus Elastic IP & Log Group audits).
7. **[5.7. Live Product Demo & Evidence](5.7-demo-evidence/)** — Inventory of deployed staging resources (`brandtracker-staging`), verified ALB/ECS readiness outputs, repository links, live domain, and production UI/Admin screenshots.
8. **[5.8. Cost Estimation & Optimization (AWS Pricing Calculator)](5.8-cost-optimization/)** — Input parameters for `calculator.aws`, real Cost Explorer reconciliation (`$4.4013` Gross / Net `$0.00` via Free Tier Credit), `$30 / $85 / $330` scenario breakdown, and 6 implemented FinOps optimizations (Pre-AI 0-token filter, 90d/365d S3 Lifecycle, S3 VPC Endpoint, PostgreSQL roadmap).
9. **[5.9. Troubleshooting, Lessons Learned & Future Work](5.9-troubleshooting-future/)** — 7 resolved real-world deployment issues (`Cohere Embed v3`, RDS Global CA SSL, ECS Exec, `ecs_rollout.py`, `cfn-lint`, SES/Hangfire/Topic Follow), key lessons learned, and multi-phase enhancement roadmap.
