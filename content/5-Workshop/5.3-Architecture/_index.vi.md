---
title: "Kiến trúc chi tiết & Luồng dữ liệu"
date: 2026-11-29
weight: 3
chapter: false
pre: " <b> 5.3. </b> "
---

### 1. Tổng quan Kiến trúc AWS 2 Availability Zones

Kiến trúc triển khai của **BrandTracker** tại region **`ap-southeast-1` (Singapore)** áp dụng mô hình **Modular Monolith container hóa** với tách biệt rạch ròi tầng tiếp nhận Web/API (`web`), tầng xử lý nền & AI (`worker` + `sentiment` sidecar), và cụm thu thập dự phòng (`crawl-primary` / `crawl-backup`).

![Kiến trúc triển khai AWS 2 AZ của BrandTracker](/images/5-Workshop/architecture/brandtracker-aws-architecture.png)

---

### 2. Phân tách Mạng, Định danh & Ranh giới Bảo mật (Network & Security Boundaries)

Mạng **VPC (`10.20.0.0/16`)** được thiết kế trải đều trên **2 Availability Zones** gồm 6 subnet chia thành 3 tầng độc lập:

| Tầng Subnet | CIDR (AZ A / AZ B) | Định tuyến (Route Table) | Thành phần nằm bên trong | Security Group & Luật truy cập |
| --- | --- | --- | --- | --- |
| **Public Subnets** | `10.20.1.0/24`<br>`10.20.2.0/24` | `0.0.0.0/0 → InternetGateway` | **Application Load Balancer (ALB)**, **NAT Gateway A** (và NAT B khi `prod`) | `AlbSecurityGroup`: mở inbound `TCP 80` (chuyển hướng 301 → HTTPS) và `TCP 443` (TLS 1.3 + ACM + gắn `AWS WAFv2`) |
| **Private App Subnets** | `10.20.11.0/24`<br>`10.20.12.0/24` | `0.0.0.0/0 → NAT Gateway`<br>`S3 Prefix List → S3VpcEndpoint` | **ECS Web**, **ECS Worker (+ ONNX Sentiment)**, **ECS Crawl Primary / Backup**, **EFS Mount Targets** | `EcsSecurityGroup`: chỉ nhận `TCP 8080` từ `AlbSecurityGroup`.<br>`CrawlSecurityGroup`: chỉ nhận `TCP 8091` từ `EcsSecurityGroup`.<br>`EfsSecurityGroup`: chỉ nhận `TCP 2049` (NFS TLS) từ `EcsSecurityGroup`. |
| **Isolated DB Subnets** | `10.20.21.0/24`<br>`10.20.22.0/24` | Chỉ route cục bộ `10.20.0.0/16` *(không có đường ra Internet)* | **Amazon RDS SQL Server** (`sqlserver-ex` staging / `sqlserver-se` Multi-AZ prod) | `RdsSecurityGroup`: chỉ nhận `TCP 1433` từ `EcsSecurityGroup`, bắt buộc TLS (`global-bundle.pem`), `PubliclyAccessible: false`. |

![Biên mạng, định danh và bảo mật của BrandTracker trên VPC 2 AZ](/images/5-Workshop/architecture/02-network-security.png)

**Các lớp bảo mật bổ sung trong `cloudformation-commercial.yaml`:**
- **KMS CMK (`alias/brandtracker-<env>`) & Key Rotation:** Tự động xoay khóa hàng năm, mã hóa đồng bộ cho RDS Storage, S3 `ArtifactsBucket`, EFS `DataProtectionFileSystem`, 4 secret trong **Secrets Manager** và **SNS Topic**.
- **Amazon EFS Access Point (`UID/GID 1654`):** Mọi container `web` và `worker` đều mount `/app/state/dataprotection` vào cùng Access Point để chia sẻ **ASP.NET Data Protection Keyring** — giúp cookie đăng nhập, CSRF token và giải mã secret không bị mất khi scale nhiều replica hoặc rolling deploy.
- **S3 Gateway VPC Endpoint (`com.amazonaws.ap-southeast-1.s3`):** Lưu lượng upload/download ảnh, artifact crawl và snapshot cấu hình đi trực tiếp qua mạng xương sống AWS (miễn phí cước NAT data processing).

---

### 3. Luồng Xử lý Dữ liệu Đầu-Cuối (Runtime, Pre-AI Cascade & Evidence Pipeline)

Hệ thống tách biệt luồng tương tác nhanh của người dùng trên container `web` (`Jobs__Enabled=false`) với luồng thu thập & phân tích nền chạy trên container `worker` (`Jobs__Enabled=true`, 2 Hangfire workers + 5 cron jobs định kỳ):

![Luồng runtime, cổng thu thập dự phòng và pipeline bằng chứng BrandTracker](/images/5-Workshop/architecture/03-runtime-data-flow.png)

1. **Định danh & Thu thập có kiểm soát:**
   - Yêu cầu nghiên cứu đi qua lớp kiểm tra ownership, Workspace C01/C02, `Idempotency-Key` và hạn mức quota.
   - `CrawlGatewayRouter` ưu tiên gọi native adapter (Playwright Chromium / API), tự động chuyển qua cổng HTTP **Crawl Primary** (`http://crawl-primary.brandtracker.internal:8091/v1/execute`) hoặc **Crawl Backup** qua **AWS Cloud Map**, kèm `SourceGovernor` cooldown và **Fenced Crawl Recovery**.
2. **Phễu Lọc Đa Tầng Pre-AI & Sidecar ONNX INT8 (`0 token` trả phí):**
   - **Tầng 1 (SignalFilter):** Loại bỏ chấm hóng, spam giveaway, bình luận chỉ có link/emoji/affiliate, xử lý cả thân bài đăng gốc (`post.Title + post.Body`) lẫn cây bình luận.
   - **Tầng 2 (Entity & Exclusion Rules):** Khớp hồ sơ nhận diện thương hiệu (`BrandIdentityProfile`) và loại trừ tên trùng theo danh sách `Exclusions`.
   - **Tầng 3 (Semantic Deduplication):** Gom nhóm các bình luận gần trùng ngữ nghĩa (`cosine >= 0.93`) để tránh đốt token lặp lại.
   - **Tầng 4 (Local ONNX INT8 Sentiment Sidecar `127.0.0.1:5192`):** Chấm cảm xúc 2 cực tính (`Vietnamese-Sentiment-visobert` + `twitter-roberta`) kèm phát hiện câu khen-chê đan xen (`Mixed`) và **11 mẫu vấn đề ABSA (`PostIssueDiagnostics`)** + **Playbook 3 giai đoạn**.
3. **Tổng hợp AI có Bằng chứng trên Amazon Bedrock (`Tầng 5`):**
   - Chỉ những ứng viên chất lượng cao (hoặc tập snapshot đã được người duyệt ghim trên **Evidence Data Lab 2D/3D**) mới được gửi sang **Amazon Bedrock Converse API** (xác thực qua `EcsTaskRole` — không dùng static API key) kèm **Bedrock Guardrails** và **Titan Embeddings V2**.
   - Code backend đối chiếu ngược từng `EvidenceSpan` về đúng phiên bản `ContentVersion` gốc trong SQL Server trước khi hiển thị.
4. **Chuyển hóa thành hành động trên Native CRM:**
   - Người dùng bấm **1-Click "Chuyển vào CRM"** để tạo hoặc ghép `Case`, `Action`, `Evidence` và theo dõi tiến độ xử lý trên **Kanban 4 cột** (`Mới`, `Đang xử lý`, `Chờ phản hồi`, `Đã giải quyết`).

---

### 4. Luồng CI/CD Phát hành, Giám sát & Phục hồi (Delivery, Observability & DR)

![Luồng CI/CD GitHub OIDC, giám sát CloudWatch/Budgets và phục hồi dữ liệu](/images/5-Workshop/architecture/04-cicd-observability-recovery.png)

- **CI/CD Gate trước khi chạm AWS:** Mọi thay đổi trên nhánh `main` chạy qua 2 cổng kiểm định bắt buộc (`quality-build.yml` + `sql-regression.yml` dùng SQL Server 2022 container thật) trước khi GitHub Actions xin token ngắn hạn qua **IAM OIDC**, build 4 image theo SHA-256 digest đẩy lên **ECR** và gọi **`scripts/ecs_rollout.py`**.
- **Rollout có `--migrate` Gate & Auto-Rollback:** Script đăng ký task definition mới, chạy Fargate one-shot `--migrate` kiểm tra `exitCode == 0`, cập nhật service `web` & `worker`, chờ ổn định. Nếu bất kỳ bước nào lỗi sẽ tự động rollback về revision ổn định trước đó và ghi biên nhận `ecs-release.json`.
- **Giám sát & Phục hồi:** Log tập trung về CloudWatch `/ecs/brandtracker-<env>` (retention 30 ngày), CloudWatch Alarms (ALB `5xx >= 10`, `UnHealthyHostCount >= 1`) + AWS Budgets (`80%` và `100%`) bắn thông báo về **Amazon SNS**, kết hợp automated backups/PITR của RDS và **AWS CloudTrail** lưu bucket riêng retention 365 ngày.
