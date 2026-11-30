---
title: "Xử lý sự cố, Bài học & Định hướng"
date: 2026-11-30
weight: 9
chapter: false
pre: " <b> 5.9. </b> "
---

### 1. Tổng hợp Sự cố Thực tế & Cách Khắc phục (Troubleshooting Log)

Trong quá trình đóng gói container, viết Infrastructure as Code và triển khai thực tế lên AWS (`ap-southeast-1`), nhóm đã gặp và xử lý triệt để các vấn đề kỹ thuật sau:

| STT | Sự cố / Lỗi gặp phải | Nguyên nhân gốc rễ | Giải pháp đã triển khai & Xác minh |
| --- | --- | --- | --- |
| **1** | **Model embedding `amazon.titan-embed-text-v2:0` lỗi khi gọi tại Singapore** | Amazon Titan Text Embeddings V2 chưa được AWS mở endpoint tại region **`ap-southeast-1`** | Giữ cấu hình thực tế trên stack sử dụng **`cohere.embed-multilingual-v3`** + **`global.anthropic.claude-sonnet-4-6`** (đã chứng minh qua IAM Task Role), đồng thời ghi chú rõ ràng đối chiếu dưới ảnh probe thử nghiệm tại Mục 5.5 |
| **2** | **Container Linux không kết nối được TLS (`Encrypt=True`) tới RDS SQL Server** | Base image `mcr.microsoft.com/dotnet/aspnet:10.0` chưa tin cậy chuỗi chứng chỉ gốc **AWS RDS Global CA** | Tải và tách `https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem` thành từng file `.crt` vào `/usr/local/share/ca-certificates/` kèm `update-ca-certificates` ngay trong `Dockerfile.web` và `Dockerfile.worker` |
| **3** | **Lệnh `aws ecs execute-command` báo lỗi khi nối `&&`** | ECS Exec thực thi trực tiếp command lên container chứ không qua interactive shell `/bin/sh -c` | Tách thành 2 lệnh độc lập trong Mục 5.4.3 (`cat /app/state/dataprotection/admin-bootstrap.txt`, sau đó `rm -f ...`) |
| **4** | **Script `ecs_rollout.py` lỗi đăng ký task definition mới khi `tags` rỗng** | AWS `ecs:RegisterTaskDefinition` từ chối mảng `"tags": []` rỗng nếu truyền trực tiếp | Loại bỏ trường `tags` khi rỗng trong `scripts/ecs_rollout.py`, bổ sung logic xử lý mất ACK và 11 unit tests (`test_ecs_rollout.py` đạt **11/11 passed**) |
| **5** | **Cảnh báo `cfn-lint` trước khi deploy CloudFormation** | Tham số điều kiện CloudFront/WAF/EFS/IAM cần đồng nhất chặt chẽ cho rule của `ap-southeast-1` | Rà soát sửa dứt điểm các lỗi P0/P1 trong `cloudformation-commercial.yaml` (1.172 dòng) tới trạng thái **0 lỗi `cfn-lint`** |
| **6** | **Lỗi hậu triển khai ngày 30/11 (SES v2, Topic Follow Worker, CRM/Thu thập URL)** | Môi trường container Linux trên AWS tách riêng `web` và `worker` làm lộ sai khác cấu hình SES runtime và điều phối Hangfire | Sửa `AwsServiceHubEndpoints.cs`, `TopicFollowService.cs`, `AdminBillingService.cs` và giao diện UI Responsive (commits `c987853` → `cc361b2`, GitHub Actions Run `#46326676302` đạt **1.033/1.033 .NET/SQL tests**) |
| **7** | **Hóa đơn tăng bất ngờ ~`$11/ngày` nếu bật `staging` 24/7** | Chạy đồng thời 4 ECS Fargate services + RDS `db.t3.small` + 1 NAT Gateway tiêu thụ `$329,95/tháng` Gross | Gắn **AWS Budgets** (`$200` + SNS alerts), đối soát Cost Explorer (`$4,4013` / Net `$0,00` qua Free Tier Credit) và thiết lập quy trình tắt ECS/Clean-up tại Mục 5.6 & 5.8 |

---

### 2. Bài học Kinh nghiệm Rút ra

1. **Infrastructure as Code + Static Linting là bắt buộc:** Chạy `cfn-lint` và tách tham số `--migrate` một lần trước khi mở lưu lượng `WebDesiredCount=1` giúp tránh hoàn toàn vòng lặp crash container khi database chưa có bảng.
2. **Bảo mật từ gốc bằng IAM Task Role & EFS Keyring:** Không dùng Static Access Key giúp pipeline GitHub OIDC gọn nhẹ, còn việc đặt **ASP.NET Data Protection Keyring** trên **Amazon EFS Access Point** (`UID/GID 1654`) là chìa khóa để cookie và CSRF token không bị vô hiệu hóa mỗi lần roll out revision mới.
3. **Kiểm thử kết hợp Chi phí (FinOps):** Tách riêng phễu lọc **ONNX INT8 (`0 token`)** trước **Amazon Bedrock**, bật **S3 Gateway VPC Endpoint** và đặt **S3 Lifecycle 90 ngày** giúp chi phí vận hành kiểm soát được ngay từ giai đoạn thiết kế chứ không đợi tới khi có hóa đơn cao.

---

### 3. Định hướng Phát triển & Mở rộng Tương lai

- **Giai đoạn 1 — Nghiệm thu Sản xuất (`STG-01`, `DR-01`, `AI-01`):** Thực hiện diễn tập khôi phục dữ liệu PITR từ RDS Snapshot sang database độc lập, đánh giá mù chất lượng trích xuất AI trên bộ nhãn chuẩn tiếng Việt và chạy tải liên tục trước khi bật thanh toán tự động.
- **Giai đoạn 2 — Tối ưu Chi phí & Tự động Co giãn (PostgreSQL + Auto Scaling):** Chuyển đổi tầng persistence EF Core & Hangfire từ SQL Server sang **Amazon RDS PostgreSQL Multi-AZ** để cắt **~70%** chi phí hạ tầng, đồng thời gắn **ECS Application Auto Scaling** kết hợp **Amazon ElastiCache (Redis)** làm backplane dùng chung cho SignalR SSE và Rate Limiter khi chạy nhiều container `web`.
- **Giai đoạn 3 — Nâng cấp Agentic AI & Hybrid Search:** Tích hợp **Amazon S3 Vectors Hybrid Search** (Vector + BM25 RRF) và **Amazon Bedrock AgentCore** để tự động điều tra nguyên nhân gốc rễ đa bước và cảnh báo sớm khủng hoảng truyền thông theo thời gian thực.
