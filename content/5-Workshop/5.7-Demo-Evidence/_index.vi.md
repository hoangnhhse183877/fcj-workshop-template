---
title: "Minh chứng sản phẩm chạy thực tế"
date: 2026-11-29
weight: 7
chapter: false
pre: " <b> 5.7. </b> "
---

### 1. Liên kết Mã nguồn, Tên miền Triển khai & Demo

- **Mã nguồn dự án (GitHub):** [https://github.com/AwsStartup/brand-tracker](https://github.com/AwsStartup/brand-tracker) *(Repository riêng tư (Private) của nhóm; sinh viên đã xác nhận truy cập bằng ảnh chụp ngày 30/11/2026. Người chấm cần được chủ sở hữu repository cấp quyền. Báo cáo công khai và bản trình diễn sản phẩm tách biệt với quyền truy cập mã nguồn riêng tư.)*
- **Tên miền triển khai live (Cloudflare DNS-only → AWS ALB):** [https://brandtracker.zill.vn](https://brandtracker.zill.vn) *(chứng chỉ SSL ACM đạt trạng thái `ISSUED`, bản ghi `CNAME` trên Cloudflare trỏ trực tiếp tới AWS ALB ở chế độ `DNS only`, endpoint `/health/ready` phản hồi `200 OK` với `{"status":"ready"}`).*
- **Video Demo sản phẩm (YouTube):** [https://www.youtube.com/watch?v=rbqkBkpI2aI](https://www.youtube.com/watch?v=rbqkBkpI2aI) *(Video quay thực tế quy trình đầu-cuối: Thu thập đa kênh → Phễu 5 tầng ONNX INT8 → Amazon Bedrock + Guardrails → Native CRM Kanban & AWS Service Hub `/admin/cloud`).*

---

### 2. Bảng Kiểm kê Tài nguyên AWS Đã Triển khai Thực tế (`ap-southeast-1`)

| Thành phần AWS | Định danh tài nguyên đã tạo (`brandtracker-staging`) | Trạng thái xác minh |
| --- | --- | --- |
| **CloudFormation Stack** | `brandtracker-staging` | `UPDATE_COMPLETE` |
| **Amazon ECR (4 Repos)** | `brandtracker-web`, `brandtracker-worker`, `brandtracker-sentiment`, `brandtracker-crawl-gateway` | Đã khởi tạo & push image |
| **Amazon ECS Services (4)** | `brandtracker-staging-web`, `-worker`, `-crawl-primary`, `-crawl-backup` | `Desired = 1 / Running = 1` (`ACTIVE`) |
| **Application Load Balancer** | `brandt-LoadB-...ap-southeast-1.elb.amazonaws.com` (Target port `8080`) | `healthy` · `/health/ready` `200 OK` |
| **ACM SSL Certificate** | `brandtracker.zill.vn` (`ap-southeast-1`) | `ISSUED` |
| **Amazon RDS SQL Server** | `brandtracker-staging-sqldatabase-...` (`sqlserver-ex`, `db.t3.small`) | `available` |
| **Amazon S3 & SNS** | `brandtracker-staging-artifactsbucket-...`, `brandtracker-staging-ops-alerts` | Đã khởi tạo theo IaC |

---

### 3. Minh chứng Giao diện Quản trị AWS & Sản phẩm Thực tế

#### 3.1. Trung tâm Điều hành 15 Dịch vụ AWS (`/admin/cloud` – Metronic v9.5.0)
Cho phép quản trị viên bật/tắt dịch vụ, kiểm tra kết nối trực tiếp, xem 6 đề xuất nâng cấp Production (Multi-AZ RDS, Crawl Primary/Backup, CloudFront + WAF, CloudTrail + Budgets + SES) và xuất bản chụp cấu hình lên **Amazon S3**:

![Trung tâm điều hành 15 dịch vụ AWS trên Admin Portal](/images/5-Workshop/evidence/aws-service-hub-15-services.png)

![Đánh giá kiến trúc AWS và lưu bản chụp JSON lên Amazon S3](/images/5-Workshop/evidence/aws-architecture-s3-snapshot.png)

#### 3.2. Không gian Sản phẩm Khách hàng (`Metronic v8.2.0 Demo 10`)
- **Quản lý Danh bạ Thương hiệu (`/brands`)** theo dõi đồng thời 5 kênh mạng xã hội và số lượng vấn đề đang mở:

![Danh bạ thương hiệu BrandTracker trên Web Product](/images/5-Workshop/evidence/web-brands-directory.png)

- **Radar Vấn đề & 1-Click AI Insight (`/explore`)** trích xuất cụm vấn đề kèm dẫn chứng nguyên văn và Playbook 3 giai đoạn, nút chuyển trực tiếp sang CRM:

![Trang Phân tích Phản hồi & 1-Click Quick Insight trên BrandTracker](/images/5-Workshop/evidence/web-explore-issue-radar.png)

- **Bảng Quản lý Vấn đề & Hành động Native CRM (`/crm` – Kanban 4 cột)** khép kín quy trình từ phản hồi mạng xã hội tới hành động khắc phục và nghiệm thu:

![Bảng Kanban 4 giai đoạn trên Native CRM BrandTracker](/images/5-Workshop/evidence/web-crm-kanban.png)
