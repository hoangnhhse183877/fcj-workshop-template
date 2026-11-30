---
title: "Tổng quan về Workshop"
date: 2026-11-29
weight: 1
chapter: false
pre: " <b> 5.1. </b> "
---

### 1. Giới thiệu bài toán & Sản phẩm BrandTracker

**BrandTracker** là nền tảng Social Listening & Brand Issue Resolution CRM do nhóm **StartUp** (FCAJ Season 4) phát triển, giúp doanh nghiệp B2C tại Việt Nam và thương hiệu cá nhân:
- **Thu thập hội thoại công khai** từ 5 mạng xã hội (**YouTube, Reddit, TikTok, Facebook, Threads**) qua native browser/API adapters kết hợp cổng dự phòng (**Agent Reach v1.6.1** & **Public Crawl**).
- **Lọc nhiễu & chấm cảm xúc tại chỗ không tốn token (0 token)** thông qua **Phễu 5 tầng Pre-AI** và sidecar **ONNX INT8** (`Vietnamese-Sentiment-visobert` + `twitter-roberta`), tách câu khen-chê đan xen (`Mixed`) và gom trùng ngữ nghĩa.
- **Trích xuất vấn đề, bằng chứng gốc & phản chứng** bằng **Amazon Bedrock Converse API (`Claude Sonnet 4.6`)** + **Guardrails** + **Cohere Embed Multilingual v3** (`cohere.embed-multilingual-v3` tại `ap-southeast-1`), đảm bảo mọi nhận định của AI đều có `EvidenceSpan` trích dẫn nguyên văn và Playbook khắc phục 3 giai đoạn.
- **Chuyển hóa thành hành động trên Native CRM** (`Brand → Case → Action → Evidence → Resolution` dạng Bảng & Kanban 4 giai đoạn) kèm hệ thống quản trị **Metronic v9.5.0 Admin Portal** và **Trung tâm Điều hành 15 dịch vụ AWS (`/admin/cloud`)**.

---

### 2. Mục tiêu kỹ thuật của Workshop

Sau khi hoàn thành Workshop, người học có thể tự tay triển khai trọn vẹn một ứng dụng **Enterprise Full-stack + AI + Multi-Platform Crawler** chuẩn production trên AWS với các năng lực cốt lõi:

1. **Cách ly mạng 2 Availability Zones:** Xây dựng VPC `10.20.0.0/16` phân tách 3 lớp subnet (**Public**, **Private App**, **Isolated Private DB** không có đường ra Internet trực tiếp), kết hợp **S3 Gateway VPC Endpoint** để tiết kiệm cước NAT Gateway.
2. **Đóng gói 4 Container chuyên biệt trên Amazon ECS Fargate:**
   - `brandtracker-web`: ASP.NET Core 10 Minimal API + Web Product (`Metronic v8.2.0`) + Admin Portal (`Metronic v9.5.0`) + chứng chỉ **AWS RDS Global CA** (`global-bundle.pem`).
   - `brandtracker-worker`: Hangfire SQL Background Server + Playwright Chromium + Python venvs + sidecar cảm xúc **ONNX INT8**.
   - `brandtracker-sentiment`: Sidecar Python FastAPI chạy model lượng tử hóa Dynamic INT8 ở loopback `127.0.0.1:5192`.
   - `brandtracker-crawl-gateway`: Cổng HTTP Agent Reach (`:8091`) chạy thành 2 service **Crawl Primary (AZ A)** và **Crawl Backup (AZ B)** phân giải qua **AWS Cloud Map** (`brandtracker.internal`).
3. **Bảo mật & Xác thực không dùng Static Keys:** Dùng **IAM Task Role** (ECS Container Credentials), **AWS Secrets Manager** (tự sinh mật khẩu 40 ký tự), **KMS CMK** (mã hóa RDS, S3, EFS, Secrets, SNS), **Amazon EFS Access Point** (`UID/GID 1654` lưu chung Data Protection keyring) và **AWS WAFv2 + HTTPS TLS 1.3**.
4. **CI/CD An toàn với Migration Gate & Auto-Rollback:** Triển khai bằng **GitHub Actions OIDC**, pin chính xác SHA-256 digest của image, chạy one-shot `--migrate` Fargate task trước khi chuyển traffic và tự động khôi phục revision cũ (`scripts/ecs_rollout.py`) nếu phát hiện lỗi.

---

### 3. Danh mục 15 dịch vụ AWS & hệ thống điều phối

| Nhóm | Dịch vụ / Thành phần | Vai trò trong BrandTracker |
| --- | --- | --- |
| **Edge & Bảo mật** | Route 53 / Cloudflare, ACM, CloudFront, AWS WAFv2, ALB | SSL/TLS (`brandtracker.zill.vn`), WAF Managed Rules, Rate Limit 1.500 req/5 phút, HTTPS → HTTP `:8080` |
| **Identity & Audit** | AWS IAM, KMS CMK, Secrets Manager, AWS CloudTrail | Task/Execution Roles, mã hóa toàn bộ lưu trữ, xoay/tiêm secrets, ghi nhật ký API audit 365 ngày |
| **Compute & Discovery** | Amazon ECR, Amazon ECS Fargate, AWS Cloud Map | 4 image registry, 4 ECS services (Web, Worker+Sentiment, Crawl Primary/Backup), private DNS `brandtracker.internal` |
| **Database & Storage** | Amazon RDS SQL Server, Amazon S3, S3 VPC Endpoint, Amazon EFS | RDS (`sqlserver-ex` staging / `sqlserver-se` Multi-AZ prod), Private S3 artifacts, EFS keyring dùng chung |
| **AI & Messaging** | Amazon Bedrock, Amazon SES v2, Amazon SNS, CloudWatch, AWS Budgets | Bedrock Converse (`Claude Sonnet 4.6`) + `Cohere Embed v3`, email xác thực, SNS Ops Alerts, Logs/Alarms & Budget 80%/100% |
