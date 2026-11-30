---
title: "Dự toán & Tối ưu chi phí"
date: 2026-11-30
weight: 8
chapter: false
pre: " <b> 5.8. </b> "
---

### 1. Bộ Thông số Dự toán cho AWS Pricing Calculator (`ap-southeast-1`)

Mọi bảng tính dưới đây được xây dựng theo đơn giá công khai của **AWS Region Singapore (`ap-southeast-1`)** cho **720 giờ/tháng**, dựa trên kịch bản tải thử nghiệm **100 lượt thu thập + 100 lượt phân tích AI/ngày** (khoảng 30M–90M input tokens và 18M output tokens/tháng cho khối lượng đầy đủ).

> **Sử dụng [AWS Pricing Calculator (`https://calculator.aws/`)](https://calculator.aws/):** Bạn có thể mở công cụ chính thức của AWS, chọn Region **`Asia Pacific (Singapore) / ap-southeast-1`** và nhập đúng các thông số bên dưới để xuất liên kết báo giá chia sẻ cho từng kịch bản (`Staging Pilot` vs `Production 2-AZ`). *(Nhóm sẽ gắn thêm liên kết share từ AWS Pricing Calculator sau khi hoàn tất phiên lưu cấu hình trên portal).*

| Dịch vụ trên `calculator.aws` | Cấu hình nhập cho `brandtracker-staging` (Thực tế đang chạy) | Cấu hình nhập cho `prod` (2-AZ HA SQL Standard) | Chi phí Staging 24/7 (`USD/tháng`) | Chi phí Staging Test (~3–7 ngày) |
| --- | --- | --- | ---: | ---: |
| **Amazon ECS Fargate** (`4 services`) | `web`: 0,5 vCPU / 1 GiB (`$22,18`)<br>`worker+sentiment`: 2 vCPU / 4 GiB (`$88,73`)<br>`crawl-primary`: 1 vCPU / 2 GiB (`$44,37`)<br>`crawl-backup`: 1 vCPU / 2 GiB (`$44,37`) | 2 tasks `web`/`worker` + 2 tasks `crawl` trải 2 AZ | **199,65** | ~10 – 45 |
| **Amazon RDS for SQL Server** | Engine **SQL Server Express**, `db.t3.small` Single-AZ (`$44,64`) + `30 GiB gp3` (`$4,14`) | **SQL Server Standard Multi-AZ**, `db.m6i.large` + `100 GiB gp3` | **48,78** | ~5 – 15 |
| **VPC NAT Gateway + Elastic IP** | 1 NAT Gateway AZ A (`$42,48`) + 1 EIP (`$3,60`) | 2 NAT Gateways (AZ A + AZ B) + Data processing | **46,08** | ~5 – 12 |
| **Application Load Balancer & IPv4** | 1 ALB (`$18,14`) + 2 Public IPv4 (`$7,20`) + LCU tối thiểu | 1 ALB + LCU cao hơn + CloudFront CDN (tuỳ chọn) | **25,34** | ~3 – 8 |
| **Bảo mật & Giám sát** | **AWS WAFv2** WebACL + 2 rule groups (`$7,00`), **4 Secrets** (`$1,60`), **KMS CMK** (`$1,00`), S3/ECR/Logs (`~$0,50`) | Thêm CloudTrail, VPC Interface Endpoints (`$93,60`), EFS Backup | **10,10** | ~5 – 10 |
| **Amazon Bedrock** *(Pay-per-token)* | `global.anthropic.claude-sonnet-4-6` / `haiku-4-5` + `cohere.embed-multilingual-v3` | Phân tầng khuyến nghị **90% Haiku + 10% Sonnet** (~`52,20 USD`) | *Theo lượt* | ~0 – 5 |
| **Tổng cộng hạ tầng (Gross trước Credit)** | Chạy liên tục 720h (`$11,00/ngày`) | Kịch bản Production Multi-AZ SQL Standard | **329,95 USD** | **~30 – 85 USD** |

---

### 2. Đối chiếu Số liệu Thực tế từ AWS Cost Explorer (Tài khoản Nhóm)

| Kỳ thanh toán (`ap-southeast-1`) | Tình trạng hạ tầng | Chi phí Gross (trước Credit) | Chi phí Net thực trả (sau `$100` Free Tier Credit) |
| --- | --- | ---: | ---: |
| **Tháng 09/2026** | Test RDS thử nghiệm & Claude Haiku 4.5 | `$0,0939` (`RDS $0,0920`, `Bedrock $0,0015`) | **`$0,00`** |
| **Tháng 10/2026** | Ngưng tài nguyên AWS, phát triển local & CI offline | `$0,0000` | **`$0,00`** |
| **Tháng 11/2026** *(29/11 · ~10–11h)* | Chạy live full stack **`brandtracker-staging`** (`4/4` ECS tasks + RDS + NAT + ALB + WAF) | **`$4,4013`** (`ECS $2,46`, `RDS $0,68`, `NAT $0,66`, `ELB $0,28`, `IPv4 $0,15`, `WAF $0,11`, `Secrets/KMS/ECR/S3 $0,07`) | **`$0,00`** *(trừ vào `$100` Free Tier Credit)* |

**Giải thích sự chênh lệch khi thực hành:**
- **Mức `~30 USD/tháng` (Single):** Chạy riêng 1 Fargate task `web` (`0,5 vCPU / 1 GiB = $22,18/tháng`) với cấu hình lưu trữ tối giản, hoặc bật cả stack `staging` trong **~3 ngày/tháng** để demo (`3 × $11,00 ≈ $33`).
- **Mức `~80–85 USD/tháng`:** Chi phí cố định nền (`$85,66/tháng` gồm NAT Gateway + ALB + IPv4 + WAF + KMS + Secrets + RDS storage) kể cả khi scale toàn bộ ECS về `0` và dừng RDS, hoặc bật cả stack trong **~7–7,5 ngày/tháng** (`7,5 × $11,00 ≈ $82,49`).
- **Mức `~330 USD/tháng` (`$329,95`):** Để cả 4 ECS Fargate services + RDS + NAT + ALB + WAF chạy liên tục **24/7 suốt 720 giờ**.

---

### 3. Chiến lược Tối ưu Chi phí Đang Áp dụng trong Kiến trúc

1. **Phễu Pre-AI 5 Tầng + Sidecar ONNX INT8 (`0 token` trả phí):** Khử spam, loại trừ tên trùng và gom trùng ngữ nghĩa (`cosine >= 0,93`) ngay trong container `sentiment` (`127.0.0.1:5192`) và bật **`AI Result Reuse`** tránh gọi lại Amazon Bedrock khi dữ liệu không đổi.
2. **S3 Lifecycle Policy & S3 Bucket Key (`cloudformation-commercial.yaml`):**
   - Rule **`ExpireTemporaryArtifacts`** (`dòng 327–331`) tự động xóa artifact tạm/export cũ trên `ArtifactsBucket` sau **90 ngày** để không tích lũy cước lưu trữ S3.
   - Rule **`ExpireOldAuditLogs`** (`dòng 1117–1121`) hết hạn nhật ký CloudTrail sau **365 ngày**, kèm `BucketKeyEnabled: true` giúp giảm tới 99% số lượng request mã hóa SSE-KMS.
3. **S3 Gateway VPC Endpoint (`$0/giờ`):** Đẩy toàn bộ traffic S3 đi trực tiếp qua xương sống AWS trong Private App Subnet, triệt tiêu cước NAT Gateway data processing (`$0,045/GB`).
4. **Serverless AI Pay-Per-Use & AWS Cloud Map:** Dùng **Amazon Bedrock** (tính phí đúng theo số token sử dụng thay vì thuê máy GPU 24/7) và dùng **AWS Cloud Map** (`brandtracker.internal`) thay cho một Application Load Balancer nội bộ thứ hai.
5. **AWS Free Tier Credit & AWS Budgets Alerts (`80%` / `100%`):** Tận dụng gói `$100` Credits trong giai đoạn OJT, bật cảnh báo email SNS qua `AWS::Budgets::Budget`, tách `staging` (`db.t3.small`, `CloudFront=false`) khỏi `prod`, và luôn giữ nút scale `ECS DesiredCount = 0` khi kết thúc phiên test.
6. **Lộ trình Tối ưu Dài hạn (~70% chi phí HA):** Chuyển EF Core + Hangfire từ **RDS SQL Server Standard Multi-AZ** (`$1.961,06/tháng`) sang **RDS PostgreSQL Multi-AZ** (`$577,70/tháng`, giảm **~70%** tổng chi phí hạ tầng mà vẫn giữ trọn kiến trúc 2 AZ).
