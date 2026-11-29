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

### 3. Quyền hạn IAM cho tài khoản triển khai (`Deploy User / Role`)

Để chạy trọn vẹn Workshop triển khai và dọn dẹp tài nguyên, IAM User hoặc Role thực thi (`aws sts get-caller-identity`) cần có các nhóm quyền tối thiểu sau (trên phạm vi region `ap-southeast-1` và tài nguyên `brandtracker-*`):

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

> **Lưu ý bảo mật:** Không sử dụng tài khoản **Root** cho các thao tác CLI hàng ngày. Trong quá trình chạy trên AWS, các container **Web**, **Worker** và **Crawl Gateway** sử dụng `EcsTaskRole` riêng với quyền tối thiểu chỉ giới hạn vào đúng `ArtifactsBucket`, `BrandTrackerKmsKey`, `AlertsTopic` và Bedrock Inference/Guardrails — không bao giờ nhúng Access Key tĩnh vào Docker image hay file cấu hình.
