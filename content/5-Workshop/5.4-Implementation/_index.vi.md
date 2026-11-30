---
title: "Các bước triển khai thực hành"
date: 2026-11-29
weight: 4
chapter: false
pre: " <b> 5.4. </b> "
---

Phần này hướng dẫn từng bước triển khai **BrandTracker** lên tài khoản AWS (`ap-southeast-1`) theo đúng runbook thực tế tại `docs/operations/aws-deployment-guide.vi.md` và hạ tầng `infra/aws/cloudformation-commercial.yaml`:

1. **[5.4.1. Chứng chỉ SSL ACM, Amazon Bedrock/SES & Đẩy 4 Image lên Amazon ECR](5.4.1-ecr-acm-bedrock/)** — Xin SSL cho `brandtracker.zill.vn`, xác thực CNAME DNS-only trên Cloudflare, mở quyền Amazon Bedrock/SES và build/push 4 container image (`web`, `worker`, `sentiment`, `crawl-gateway`) có tích hợp chứng chỉ **AWS RDS Global CA (`global-bundle.pem`)**.
2. **[5.4.2. Kiểm định cfn-lint & Triển khai Stack CloudFormation 2 AZ](5.4.2-cloudformation-stack/)** — Chạy kiểm định static với `cfn-lint==1.60.1`, lấy digest SHA-256 của 4 ECR image và khởi tạo stack `brandtracker-staging` (hoặc `prod`) ở trạng thái `WebDesiredCount=0`, `WorkerDesiredCount=0`.
3. **[5.4.3. Migration SQL Server, Bootstrap Admin & Mở lưu lượng ECS](5.4.3-migration-bootstrap/)** — Chạy one-shot ECS Fargate task trong Private App Subnet để migrate EF Core (`--migrate`), khởi tạo tài khoản Admin lên ổ EFS (`--bootstrap-admin`), mở lưu lượng `Web` / `Worker` và đọc mật khẩu Admin lần đầu an toàn.
4. **[5.4.4. Cloudflare DNS/Proxy, Admin Cloud Hub (`/admin/cloud`) & GitHub Actions OIDC](5.4.4-dns-adminhub-cicd/)** — Trỏ CNAME `brandtracker.zill.vn` vào ALB, cấu hình toàn bộ 15 dịch vụ AWS ngay trên giao diện **Metronic v9.5.0 Admin (`/admin/cloud`)** và thiết lập CI/CD rollout + auto-rollback qua **GitHub Actions OIDC**.
