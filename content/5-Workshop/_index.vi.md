---
title: "Workshop"
date: 2026-11-29
lastmod: 2026-11-30
weight: 5
chapter: false
pre: " <b> 5. </b> "
---

# Triển khai Nền tảng BrandTracker lên AWS Cloud (2-AZ VPC, ECS Fargate, RDS SQL Server, S3, Amazon Bedrock & CI/CD OIDC)

> **Nguồn và phạm vi đóng góp:** Đây là Workshop chung của nhóm StartUp (FCAJ - FPT - Season 4) về dự án BrandTracker, được đưa vào báo cáo cá nhân từ [Workshop của nhóm](https://huyplay.github.io/fcaj-workshop/vi/5-workshop/) và [mã nguồn tài liệu](https://github.com/huyplay/fcaj-workshop/tree/main/content/5-Workshop). Các hướng dẫn triển khai, kết quả kiểm thử và ảnh minh chứng là kết quả chung của nhóm; không đồng nghĩa với việc cá nhân em thực hiện toàn bộ hạ tầng. Trọng tâm công việc cá nhân được trình bày tại [Worklog](../1-worklog/).


Workshop kỹ thuật này hướng dẫn chi tiết toàn bộ quy trình thiết kế, đóng gói container, triển khai hạ tầng dưới dạng mã (IaC) bằng **AWS CloudFormation**, vận hành **Amazon ECS Fargate** (Web, Worker + Sidecar ONNX INT8, Crawl Primary/Backup), kết nối **Amazon RDS for SQL Server**, **Amazon S3**, **Amazon EFS**, **Amazon Bedrock**, giám sát bằng **CloudWatch / SNS / AWS Budgets / CloudTrail** và tự động hóa phát hành không gián đoạn qua **GitHub Actions OIDC** cho dự án **BrandTracker** tại region Singapore (`ap-southeast-1`).


> **Cập nhật ngày 30/11/2026:** Các bước triển khai, ảnh minh chứng và kết quả kiểm thử được đồng bộ theo [nguồn mới nhất của nhóm](https://github.com/huyplay/fcaj-workshop/tree/ae658912b05210988f71a717e6b703a3658d42db/content/5-Workshop). Mục 5.4.1 ghi nhận cấu hình model triển khai tại Singapore đã điều chỉnh (embedding Cohere và các lựa chọn suy luận Bedrock mới); các mục khác vẫn giữ mô tả kiến trúc và minh chứng kiểm tra Titan trước đó theo tài liệu nhóm. Không xem các nội dung này là xác nhận độc lập về khả năng sử dụng Titan V2 tại Singapore hiện nay. Tham khảo mục 5.4.1 để biết hướng dẫn triển khai mới nhất. Số liệu kiểm thử của Proposal ngày 27/11 và Workshop ngày 30/11 thuộc hai thời điểm báo cáo khác nhau.

### Nội dung Workshop (7 phần theo chuẩn FCAJ)

1. **[5.1. Tổng quan về Workshop (Overview)](5.1-overview/)** — Bài toán thực tế, mục tiêu kỹ thuật, phạm vi 15 dịch vụ AWS và thành phần sản phẩm **BrandTracker**.
2. **[5.2. Điều kiện tiên quyết (Prerequisite)](5.2-prerequisite/)** — Yêu cầu tài khoản AWS (`ap-southeast-1`), tên miền/Cloudflare DNS (`zill.vn`), công cụ cục bộ (AWS CLI v2, Docker Desktop, .NET 10, Python, `cfn-lint`), chính sách quyền IAM tối thiểu và kích hoạt Amazon Bedrock / SES.
3. **[5.3. Kiến trúc chi tiết & Luồng dữ liệu (Architecture & Data Flow)](5.3-architecture/)** — Phân tích mạng VPC 2 AZ (`10.20.0.0/16`), ranh giới bảo mật SG/KMS/Secrets Manager/EFS, luồng thu thập đa cổng → phễu lọc 5 tầng Pre-AI (ONNX INT8 0 token) → Amazon Bedrock Converse → Native CRM, và luồng CI/CD + Backup/DR.
4. **[5.4. Các bước triển khai thực hành (Step-by-Step Lab Guide)](5.4-implementation/)**
   - **[5.4.1. Chứng chỉ SSL ACM, Amazon Bedrock/SES & 4 Amazon ECR Images](5.4-implementation/5.4.1-ecr-acm-bedrock/)**
   - **[5.4.2. Kiểm định cfn-lint & Triển khai Stack CloudFormation 2 AZ](5.4-implementation/5.4.2-cloudformation-stack/)**
   - **[5.4.3. Migration SQL Server (`--migrate`), Bootstrap Admin & Mở lưu lượng ECS](5.4-implementation/5.4.3-migration-bootstrap/)**
   - **[5.4.4. Cấu hình Cloudflare DNS/Proxy, Admin Cloud Hub (`/admin/cloud`) & GitHub OIDC](5.4-implementation/5.4.4-dns-adminhub-cicd/)**
5. **[5.5. Kiểm thử & Đo lường (Testing & Validation)](5.5-testing-validation/)** — Kiểm tra ALB Target Health, `/health/ready`, CloudWatch Logs & Alarms, SNS & AWS Budgets, Bedrock Live Probe, 5-Layer Simulator và bộ kiểm thử tự động (.NET/SQL, Node UI, Python Evaluation, ECS Rollout).
6. **[5.6. Dọn dẹp tài nguyên (Clean-up)](5.6-cleanup/)** — Quy trình thu hồi hạ tầng đúng thứ tự tránh lỗi phụ thuộc (scale ECS về 0, làm rỗng S3, xóa CloudFormation stack & snapshot/EFS giữ lại, xóa ECR, DNS và ACM).
7. **[5.7. Minh chứng sản phẩm chạy thực tế (Demo & Live Evidence)](5.7-demo-evidence/)** — Danh mục tài nguyên thực tế đã triển khai (`brandtracker-staging`), kết quả kiểm tra sức khỏe ALB/ECS, kho mã nguồn, liên kết demo & bộ ảnh chụp màn hình sản phẩm.
