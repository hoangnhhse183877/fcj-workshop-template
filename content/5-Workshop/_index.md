---
title: "Workshop"
date: 2026-11-29
lastmod: 2026-11-30
weight: 5
chapter: false
pre: " <b> 5. </b> "
---

# Deploying BrandTracker on AWS Cloud (2-AZ VPC, ECS Fargate, RDS SQL Server, S3, Amazon Bedrock & OIDC CI/CD)

> **Source and scope of contribution:** This is the shared BrandTracker workshop of the StartUp team (FCAJ - FPT - Season 4), included in this individual report from the [team workshop](https://huyplay.github.io/fcaj-workshop/vi/5-workshop/) and its [documentation source](https://github.com/huyplay/fcaj-workshop/tree/main/content/5-Workshop). Deployment instructions, test results and evidence are shared team results, not a claim that I individually implemented the entire infrastructure. My individual AI-focused work is described in the [Worklog](../1-worklog/).


This technical workshop documents the complete end-to-end engineering workflow to containerize, provision via **AWS CloudFormation**, deploy on **Amazon ECS Fargate** (Web, Worker + ONNX INT8 Sentiment Sidecar, and Crawl Primary/Backup), integrate **Amazon RDS for SQL Server**, **Amazon S3**, **Amazon EFS**, and **Amazon Bedrock**, monitor via **CloudWatch / SNS / AWS Budgets / CloudTrail**, and automate zero-downtime releases through **GitHub Actions OIDC** for **BrandTracker** in AWS Singapore (`ap-southeast-1`).


> **Update on November 30, 2026:** The implementation steps, deployment screenshots and validation results have been synchronized with the [latest team source](https://github.com/huyplay/fcaj-workshop/tree/ae658912b05210988f71a717e6b703a3658d42db/content/5-Workshop). Section 5.4.1 records the revised Singapore deployment model configuration (Cohere embeddings and updated Bedrock inference options); other sections retain the earlier Titan-based architecture and probe evidence from the team source. These should not be read as independent confirmation that Titan V2 is currently available in Singapore. See section 5.4.1 for the latest deployment guidance. The November 27 proposal and November 30 workshop test counts describe different reporting snapshots.

### Workshop Contents (7 FCAJ Sections)

1. **[5.1. Workshop Overview](5.1-overview/)** — Real-world problem statement, technical objectives, scope across 15 AWS services, and **BrandTracker** components.
2. **[5.2. Prerequisites](5.2-prerequisite/)** — AWS account (`ap-southeast-1`), DNS/Cloudflare (`zill.vn`), local CLI & container toolchain (AWS CLI v2, Docker Desktop, .NET 10, Python, `cfn-lint`), least-privilege IAM permissions, and Amazon Bedrock / SES enablement.
3. **[5.3. Detailed Architecture & Data Flow](5.3-architecture/)** — 2-AZ VPC networking (`10.20.0.0/16`), security boundaries (Security Groups, KMS, Secrets Manager, EFS), multi-gateway ingestion → 5-layer Pre-AI filter cascade (local ONNX INT8, 0 paid tokens) → Amazon Bedrock Converse → Native CRM, plus CI/CD and backup/DR flows.
4. **[5.4. Step-by-Step Implementation Lab Guide](5.4-implementation/)**
   - **[5.4.1. ACM SSL Certificate, Bedrock/SES & 4 Amazon ECR Images](5.4-implementation/5.4.1-ecr-acm-bedrock/)**
   - **[5.4.2. cfn-lint Validation & 2-AZ CloudFormation Stack Deployment](5.4-implementation/5.4.2-cloudformation-stack/)**
   - **[5.4.3. SQL Server Migration (`--migrate`), Bootstrap Admin & ECS Scale-Up](5.4-implementation/5.4.3-migration-bootstrap/)**
   - **[5.4.4. Cloudflare DNS/Proxy, Admin Cloud Hub (`/admin/cloud`) & GitHub OIDC](5.4-implementation/5.4.4-dns-adminhub-cicd/)**
5. **[5.5. Testing & Validation](5.5-testing-validation/)** — Verifying ALB Target Health, `/health/ready`, CloudWatch Logs & Alarms, SNS & AWS Budgets, Bedrock Live Probe, 5-Layer Simulator, and automated test suites (.NET/SQL, Node UI, Python Evaluation, ECS Rollout).
6. **[5.6. Resource Clean-Up](5.6-cleanup/)** — Ordered teardown sequence to avoid dependency locks or orphaned bills (scaling ECS to 0, emptying S3 buckets, deleting the CloudFormation stack and retained RDS/EFS/KMS resources, removing ECR repos, DNS records, and ACM certificates).
7. **[5.7. Live Product Demo & Evidence](5.7-demo-evidence/)** — Inventory of deployed staging resources (`brandtracker-staging`), verified ALB/ECS readiness outputs, repository links, demo links, and production UI/Admin screenshots.
