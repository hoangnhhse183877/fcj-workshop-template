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

### 3. Separation of IAM Duties & Least Privilege (Security Pillar)

This workshop enforces strict separation between **stack deployment permissions (Deployer)** and **runtime container permissions (`EcsTaskRole`)**:

#### 3.1. Runtime `EcsTaskRole` — Least-Privilege Policy Enforced on Running Containers
Inside `infra/aws/cloudformation-commercial.yaml`, the **Web**, **Worker**, and **Crawl Gateway** containers receive strictly ARN-scoped permissions tied to `ArtifactsBucket`, `BrandTrackerKmsKey`, `AlertsTopic`, and Bedrock Models/Guardrails — zero IAM, EC2, RDS, or VPC control-plane privileges and zero static AWS keys:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:PutObject", "s3:GetObject", "s3:DeleteObject"],
      "Resource": "arn:aws:s3:::brandtracker-<env>-artifactsbucket-*/*"
    },
    {
      "Effect": "Allow",
      "Action": ["kms:Decrypt", "kms:GenerateDataKey"],
      "Resource": "arn:aws:kms:ap-southeast-1:<account-id>:key/<kms-key-id>"
    },
    {
      "Effect": "Allow",
      "Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
      "Resource": [
        "arn:aws:bedrock:*::foundation-model/*",
        "arn:aws:bedrock:*:<account-id>:inference-profile/*",
        "arn:aws:bedrock:*:<account-id>:application-inference-profile/*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": ["bedrock:ApplyGuardrail"],
      "Resource": "arn:aws:bedrock:ap-southeast-1:<account-id>:guardrail/*"
    },
    {
      "Effect": "Allow",
      "Action": ["sns:Publish"],
      "Resource": "arn:aws:sns:ap-southeast-1:<account-id>:brandtracker-<env>-ops-alerts"
    },
    {
      "Effect": "Allow",
      "Action": ["cloudwatch:PutMetricData", "ses:SendEmail", "ssmmessages:CreateControlChannel", "ssmmessages:CreateDataChannel", "ssmmessages:OpenControlChannel", "ssmmessages:OpenDataChannel"],
      "Resource": "*"
    }
  ]
}
```

#### 3.2. Deployer Provisioning Policy (Used Only During CloudFormation Provisioning)
To allow the operator CLI or **GitHub Actions IAM OIDC Role** to provision VPCs, Security Groups, ECS, RDS, WAFv2, KMS, and Secrets Manager resources, the provisioning principal requires the CloudFormation permissions below (scoped via `aws:RequestedRegion` conditions and never attached to runtime application tasks):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "BrandTrackerStackProvisioning",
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
      "Resource": "*",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": ["ap-southeast-1", "us-east-1"]
        }
      }
    }
  ]
}
```

> **Security Hygiene:** Never use the AWS **Root** user for daily operations or grant provisioning policies to application containers. Access to read **Secrets Manager** values is isolated to **`EcsExecutionRole`** (scoped to `/brandtracker/<env>/*`) so secrets are injected only at task startup.
