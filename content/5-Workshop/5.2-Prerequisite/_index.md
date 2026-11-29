---
title: "Prerequisites"
date: 2026-11-29
weight: 2
chapter: false
pre: " <b> 5.2. </b> "
---

### 1. Cloud Accounts & Domain Requirements

1. **AWS Account** enabled for **`ap-southeast-1` (Singapore)**:
   - Use **`EnvironmentName=staging`** (`sqlserver-ex` Single-AZ `db.t3.small`, 1 NAT Gateway, `EnableCloudFront=false`) for cost-efficient validation.
   - Switch to **`EnvironmentName=prod`** (`sqlserver-se` Multi-AZ `db.m6i.large`, 2 NAT Gateways) for production High Availability.
2. **Custom Domain & DNS (Cloudflare or Route 53):**
   - This lab uses **`brandtracker.zill.vn`** managed under **Cloudflare** (Option A: Cloudflare → AWS ALB + AWS WAF).
3. **GitHub Repository** (`brand-tracker`) with permissions to configure **Environments (`staging`, `prod`)** and the **`AWS_DEPLOY_ROLE_ARN`** secret for OIDC CI/CD.

---

### 2. Local Workstation Toolchain (Windows / macOS / Linux)

| Tool | Recommended Version | Purpose |
| --- | --- | --- |
| **AWS CLI v2** | `>= 2.15` | IAM authentication, ACM validation, ECR pushes, CloudFormation deploy, ECS `run-task` & `execute-command` |
| **Docker Desktop** | Engine running (Buildx) | Build & push all 4 container images (`web`, `worker`, `sentiment`, `crawl-gateway`) |
| **.NET SDK** | `10.0.x` | Build and test `BrandTracker.slnx` |
| **Node.js & npm** | `24.x` (or `>= 20`) | TypeScript checking & bundling for Web Product and Admin Portal (`Metronic v9.5.0`) |
| **Python & `cfn-lint`** | Python `3.12` + `cfn-lint==1.60.1` | Static CloudFormation linting prior to deploy and unit-testing `ecs_rollout.py` |
| **Git & PowerShell** | Git `>= 2.40`, PowerShell `7+` | Source control and executing self-contained deployment commands |

Verify your local toolchain before starting:

```powershell
aws --version
docker --version
dotnet --version
python --version
cfn-lint --version
```

---

### 3. Minimum IAM Permissions for Deployment

The IAM User or Role used for provisioning (`aws sts get-caller-identity`) requires permissions across the core AWS services orchestrated by `cloudformation-commercial.yaml`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "BrandTrackerWorkshopProvisioning",
      "Effect": "Allow",
      "Action": [
        "acm:ListCertificates",
        "acm:RequestCertificate",
        "acm:DescribeCertificate",
        "acm:DeleteCertificate",
        "budgets:CreateBudget",
        "budgets:ModifyBudget",
        "budgets:DeleteBudget",
        "budgets:ViewBudget",
        "cloudfront:*",
        "cloudformation:*",
        "cloudtrail:*",
        "cloudwatch:*",
        "ec2:*",
        "ecr:*",
        "ecs:*",
        "elasticfilesystem:*",
        "elasticloadbalancing:*",
        "iam:CreateRole",
        "iam:DeleteRole",
        "iam:GetRole",
        "iam:PassRole",
        "iam:AttachRolePolicy",
        "iam:DetachRolePolicy",
        "iam:PutRolePolicy",
        "iam:DeleteRolePolicy",
        "iam:CreateServiceLinkedRole",
        "kms:*",
        "logs:*",
        "rds:*",
        "s3:*",
        "secretsmanager:*",
        "servicediscovery:*",
        "sns:*",
        "wafv2:*"
      ],
      "Resource": "*"
    }
  ]
}
```

> **Security Hygiene:** Never use the AWS **Root** user for daily CLI operations. At runtime on AWS, the **Web**, **Worker**, and **Crawl Gateway** containers assume a scoped `EcsTaskRole` granting access strictly to `ArtifactsBucket`, `BrandTrackerKmsKey`, `AlertsTopic`, and Amazon Bedrock Inference/Guardrails — no static AWS keys are ever baked into images or configuration files.
