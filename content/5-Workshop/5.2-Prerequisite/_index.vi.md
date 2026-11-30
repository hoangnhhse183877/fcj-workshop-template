---
title: "Điều kiện tiên quyết"
date: 2026-11-29
weight: 2
chapter: false
pre: " <b> 5.2. </b> "
---

### 1. Tài khoản & Dịch vụ Cloud cần chuẩn bị

1. **Tài khoản AWS** có quyền triển khai tại region **`ap-southeast-1` (Singapore)**:
   - Nếu chạy thử nghiệm tiết kiệm chi phí: dùng cấu hình **`EnvironmentName=staging`** (`sqlserver-ex` Single-AZ `db.t3.small`, 1 NAT Gateway, `EnableCloudFront=false`).
   - Nếu chạy High Availability production: dùng cấu hình **`EnvironmentName=prod`** (`sqlserver-se` Multi-AZ `db.m6i.large`, 2 NAT Gateways).
2. **Tên miền & DNS (Cloudflare hoặc Route 53):**
   - Trong bài lab thực tế sử dụng subdomain **`brandtracker.zill.vn`** quản lý DNS trên **Cloudflare** (Phương án A: Cloudflare → AWS ALB + AWS WAF).
3. **Tài khoản GitHub** (chứa mã nguồn `brand-tracker`) có quyền cấu hình **Environments (`staging`, `prod`)** và **Secrets (`AWS_DEPLOY_ROLE_ARN`)** để chạy CI/CD OIDC.

---

### 2. Công cụ cần cài đặt trên máy trạm (Windows / macOS / Linux)

| Công cụ | Phiên bản khuyến nghị | Mục đích sử dụng |
| --- | --- | --- |
| **AWS CLI v2** | `>= 2.15` | Xác thực IAM, xin chứng chỉ ACM, đẩy image ECR, deploy CloudFormation, chạy ECS `run-task` & `execute-command` |
| **Docker Desktop** | Engine running (Buildx) | Build & push 4 container image (`web`, `worker`, `sentiment`, `crawl-gateway`) |
| **.NET SDK** | `10.0.x` | Build, kiểm thử `BrandTracker.slnx` và phát hành local |
| **Node.js & npm** | `24.x` (hoặc `>= 20`) | Kiểm thử TypeScript/esbuild cho Web Product & Admin Portal (`Metronic v9.5.0`) |
| **Python & `cfn-lint`** | Python `3.12` + `cfn-lint==1.60.1` | Kiểm tra cú pháp & rule AWS CloudFormation trước khi deploy, chạy test `ecs_rollout.py` |
| **Git & PowerShell** | Git `>= 2.40`, PowerShell `7+` | Quản lý mã nguồn và thực thi các khối lệnh tự động |

Kiểm tra nhanh công cụ trên PowerShell trước khi bắt đầu:

```powershell
aws --version
docker --version
dotnet --version
python --version
cfn-lint --version
```

---

### 3. Phân tách Quyền IAM theo Nguyên tắc Least Privilege (Security Pillar)

Workshop áp dụng mô hình **tách bạch tuyệt đối quyền triển khai (Deployer)** và **quyền thực thi ứng dụng (`EcsTaskRole`)**:

#### 3.1. Runtime `EcsTaskRole` — Quyền tối thiểu cho Container đang chạy trên AWS
Trong `infra/aws/cloudformation-commercial.yaml`, các container **Web**, **Worker** và **Crawl Gateway** chỉ được gắn đúng các quyền cần thiết gắn theo từng ARN tài nguyên (`ArtifactsBucket`, `BrandTrackerKmsKey`, `AlertsTopic` và Bedrock Guardrails/Models), hoàn toàn **không có quyền quản trị IAM, EC2, RDS hay VPC** và **không nhúng Static Access Key**:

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

#### 3.2. Deployer Provisioning Policy (Chỉ dùng khi khởi tạo / cập nhật CloudFormation)
Để CLI của người vận hành hoặc **GitHub Actions IAM OIDC Role** triển khai trọn bộ stack IaC (tạo VPC, Security Group, ECS, RDS, WAFv2, KMS, Secrets Manager), IAM Principal triển khai cần nhóm quyền Provisioning dưới đây (khuyến nghị gắn thêm điều kiện `Condition` giới hạn `aws:RequestedRegion = ap-southeast-1`):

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

> **Lưu ý bảo mật:** Tuyệt đối không dùng tài khoản **AWS Root** cho thao tác hàng ngày và không gắn quyền Provisioning vào container runtime. Quyền đọc Secret từ **Secrets Manager** chỉ nằm ở **`EcsExecutionRole`** (giới hạn vào 4 secret `/brandtracker/<env>/*`) để ECS Agent tiêm biến môi trường lúc khởi động container.
