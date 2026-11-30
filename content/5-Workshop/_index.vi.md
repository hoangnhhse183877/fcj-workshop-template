---
title: "Workshop"
date: 2026-11-29
lastmod: 2026-11-30
weight: 5
chapter: false
pre: " <b> 5. </b> "
---

# Triển khai Nền tảng BrandTracker lên AWS Cloud (2-AZ VPC, ECS Fargate, RDS SQL Server, S3, Amazon Bedrock & CI/CD OIDC)

Workshop kỹ thuật này hướng dẫn chi tiết toàn bộ quy trình thiết kế, đóng gói container, triển khai hạ tầng dưới dạng mã (IaC) bằng **AWS CloudFormation**, vận hành **Amazon ECS Fargate** (Web, Worker + Sidecar ONNX INT8, Crawl Primary/Backup), kết nối **Amazon RDS for SQL Server**, **Amazon S3**, **Amazon EFS**, **Amazon Bedrock**, giám sát bằng **CloudWatch / SNS / AWS Budgets / CloudTrail** và tự động hóa phát hành không gián đoạn qua **GitHub Actions OIDC** cho dự án **BrandTracker** tại region Singapore (`ap-southeast-1`).

> **Nguồn và phạm vi đóng góp:** Đây là Workshop chung của nhóm StartUp (FCAJ - FPT - Season 4) về dự án BrandTracker, được đưa vào báo cáo cá nhân từ [Workshop của nhóm](https://huyplay.github.io/fcaj-workshop/vi/5-workshop/) và [mã nguồn tài liệu](https://github.com/huyplay/fcaj-workshop/tree/main/content/5-Workshop). Các hướng dẫn triển khai, kết quả kiểm thử và ảnh minh chứng là kết quả chung của nhóm; không đồng nghĩa với việc cá nhân em thực hiện toàn bộ hạ tầng. Trọng tâm công việc cá nhân được trình bày tại [Worklog](../1-worklog/).

> **Cập nhật ngày 30/11/2026:** Đồng bộ theo [phiên bản mới của nhóm](https://github.com/huyplay/fcaj-workshop/tree/24bf40ab4a893b93b0ff0feac80e25a7ca3a0c14/content/5-Workshop), gồm mục 5.8 và 5.9. Theo nhóm, staging tại Singapore dùng Claude Sonnet 4.6 và Cohere Embed Multilingual v3; ảnh Titan V2 tại mục 5.5 là minh chứng kiểm tra trước đó. Dự toán và chi phí quan sát của nhóm được phân biệt trong Proposal cập nhật và mục 5.8. Cấu hình triển khai, model, kết quả kiểm thử và số liệu chi phí do nhóm báo cáo, chưa được kiểm chứng độc lập.

### Nội dung Workshop (9 phần theo chuẩn FCAJ)

1. **[5.1. Tổng quan về Workshop (Overview)](5.1-overview/)** — Bài toán thực tế, mục tiêu kỹ thuật, phạm vi 15 dịch vụ AWS và thành phần sản phẩm **BrandTracker**.
2. **[5.2. Điều kiện tiên quyết (Prerequisite)](5.2-prerequisite/)** — Yêu cầu tài khoản AWS (`ap-southeast-1`), tên miền/Cloudflare DNS (`zill.vn`), công cụ cục bộ (AWS CLI v2, Docker Desktop, .NET 10, Python, `cfn-lint`), phân tách IAM Least Privilege (`EcsTaskRole` vs Deployer) và kích hoạt Amazon Bedrock / SES.
3. **[5.3. Kiến trúc chi tiết, Lựa chọn dịch vụ & Luồng dữ liệu (Architecture & Rationale)](5.3-architecture/)** — Phân tích mạng VPC 2 AZ (`10.20.0.0/16`), ranh giới bảo mật, luồng thu thập đa cổng → phễu lọc 5 tầng Pre-AI (ONNX INT8 0 token) → Amazon Bedrock Converse → Native CRM, căn cứ lựa chọn dịch vụ & độ tin cậy.
4. **[5.4. Các bước triển khai thực hành (Step-by-Step Lab Guide)](5.4-implementation/)**
   - **[5.4.1. Chứng chỉ SSL ACM, Amazon Bedrock/SES & 4 Amazon ECR Images](5.4-implementation/5.4.1-ecr-acm-bedrock/)**
   - **[5.4.2. Kiểm định cfn-lint & Triển khai Stack CloudFormation 2 AZ](5.4-implementation/5.4.2-cloudformation-stack/)**
   - **[5.4.3. Migration SQL Server (`--migrate`), Bootstrap Admin & Mở lưu lượng ECS](5.4-implementation/5.4.3-migration-bootstrap/)**
   - **[5.4.4. Cấu hình Cloudflare DNS/Proxy, Admin Cloud Hub (`/admin/cloud`) & GitHub OIDC](5.4-implementation/5.4.4-dns-adminhub-cicd/)**
5. **[5.5. Kiểm thử & Đo lường (Testing, API cURL & Error Validation)](5.5-testing-validation/)** — Kiểm tra ALB Target Health, API `cURL` (`200` / `401` / `400` / `429`), xác thực DB RDS, CloudWatch Logs & Alarms, SNS & AWS Budgets, Bedrock Live Probe, 5-Layer Simulator và bộ kiểm thử tự động.
6. **[5.6. Dọn dẹp tài nguyên (Clean-up)](5.6-cleanup/)** — Quy trình thu hồi hạ tầng đúng thứ tự tránh lỗi phụ thuộc (làm rỗng S3, xóa CloudFormation stack & snapshot/EFS/KMS giữ lại, xóa ECR, DNS, ACM và hậu kiểm Elastic IP / Log Groups).
7. **[5.7. Minh chứng sản phẩm chạy thực tế (Demo & Live Evidence)](5.7-demo-evidence/)** — Danh mục tài nguyên thực tế đã triển khai (`brandtracker-staging`), kết quả kiểm tra sức khỏe ALB/ECS, kho mã nguồn, liên kết demo & bộ ảnh chụp màn hình sản phẩm.
8. **[5.8. Dự toán & Tối ưu chi phí (AWS Pricing Calculator & FinOps)](5.8-cost-optimization/)** — Bộ thông số chuẩn nhập vào `calculator.aws`, đối chiếu Cost Explorer thực tế (`$4,4013` Gross / Net `$0,00` qua Free Tier Credit), bảng `$30 / $85 / $330` và 6 chiến lược tối ưu (Pre-AI 0-token, S3 Lifecycle 90d/365d, S3 VPC Endpoint, lộ trình PostgreSQL).
9. **[5.9. Xử lý sự cố, Bài học & Định hướng (Troubleshooting & Future Work)](5.9-troubleshooting-future/)** — Nhật ký 7 lỗi thực tế đã khắc phục (`Cohere Embed v3`, RDS Global CA SSL, ECS Exec, `ecs_rollout.py`, `cfn-lint`, SES/Hangfire/Topic Follow), bài học kinh nghiệm và lộ trình mở rộng tương lai.
