---
title: "Kiểm thử & Đo lường (Logs, Metrics, Alerts)"
date: 2026-11-29
weight: 5
chapter: false
pre: " <b> 5.5. </b> "
---

### 1. Kiểm tra Trạng thái Hạ tầng CloudFormation, ECS & ALB Health Check

Sau khi hoàn tất triển khai tại `ap-southeast-1`, kiểm tra trực tiếp trạng thái CloudFormation stack, 4 ECS Fargate services, tình trạng healthy của ALB Target Group và phản hồi HTTPS từ `/health/ready`:

```powershell
$env:AWS_REGION = "ap-southeast-1"
$ENV_NAME = "staging"
$CLUSTER  = "brandtracker-$ENV_NAME"

# 1. Kiểm tra trạng thái Stack & Services
aws cloudformation describe-stacks --stack-name $CLUSTER --region $env:AWS_REGION `
  --query "Stacks[0].{Name:StackName,Status:StackStatus}" --output table

aws ecs describe-services --cluster $CLUSTER `
  --services "$CLUSTER-web" "$CLUSTER-worker" "$CLUSTER-crawl-primary" "$CLUSTER-crawl-backup" `
  --region $env:AWS_REGION `
  --query "services[*].{Service:serviceName,Desired:desiredCount,Running:runningCount,Status:status}" --output table

# 2. Kiểm tra ALB Target Group Health (/health/ready trên port 8080)
$ALB_ARN = (aws elbv2 describe-load-balancers --region $env:AWS_REGION `
  --query "LoadBalancers[?contains(LoadBalancerName,'brandt')].LoadBalancerArn | [0]" --output text).Trim()
$TG_ARN = (aws elbv2 describe-target-groups --load-balancer-arn $ALB_ARN --region $env:AWS_REGION `
  --query "TargetGroups[0].TargetGroupArn" --output text).Trim()
aws elbv2 describe-target-health --target-group-arn $TG_ARN --region $env:AWS_REGION `
  --query "TargetHealthDescriptions[*].{Port:Target.Port,State:TargetHealth.State,Reason:TargetHealth.Reason}" --output table
```

**Kết quả ghi nhận thực tế trên `brandtracker-staging`:**
- Stack `brandtracker-staging`: **`UPDATE_COMPLETE`**
- 4 ECS Fargate Services (`web`, `worker`, `crawl-primary`, `crawl-backup`): đều **`Desired = 1 / Running = 1` (`ACTIVE`)**
- RDS SQL Server Express (`db.t3.small`): **`available`**
- ALB Target Group (`port 8080`): **`healthy`**
- Kiểm tra HTTPS endpoint qua chứng chỉ ACM `brandtracker.zill.vn`: `/health/ready` trả `{"status":"ready"}` (`200 OK`), trang chủ `/` trả **`HTTP 200`**.

![EC2 Load Balancers xác nhận Application Load Balancer của BrandTracker đang Active](/images/5-Workshop/deploy/11-alb-load-balancer-active.png)

---

### 2. Kiểm thử API (`cURL`), Kịch bản Lỗi & Xác thực Dữ liệu RDS SQL Server

Thực hiện các request trực tiếp tới endpoint thực tế `https://brandtracker.zill.vn` để kiểm chứng đồng thời **luồng thành công**, **kiểm tra kết nối Database RDS** và **phản ứng của hệ thống trước các kịch bản lỗi / bảo mật**:

```powershell
# 2.1. Kiểm tra Health & kết nối TLS tới Amazon RDS SQL Server (ProblemDbContext)
curl.exe -s -i https://brandtracker.zill.vn/health/live
# Kết quả: HTTP/1.1 200 OK -> {"status":"live"}

curl.exe -s -i https://brandtracker.zill.vn/health/ready
# Kết quả: HTTP/1.1 200 OK -> {"status":"ready"} (đọc thực tế bảng Contents trên RDS)

# 2.2. Kịch bản LỖI 1: Truy cập API nội bộ khi chưa đăng nhập (expect 401 Unauthorized)
curl.exe -s -i https://brandtracker.zill.vn/api/status
# Kết quả: HTTP/1.1 401 Unauthorized -> {"status":401,"title":"Vui lòng đăng nhập để tiếp tục."}

# 2.3. Kịch bản LỖI 2: Gửi POST sai định dạng / thiếu Anti-Forgery CSRF token (expect 400 Bad Request)
curl.exe -s -i -X POST -H "Content-Type: application/json" -d "{}" https://brandtracker.zill.vn/api/account/login
# Kết quả: HTTP/1.1 400 Bad Request -> {"status":400,"title":"Phiên xác nhận đã hết hạn. Hãy tải lại trang."}
```

- **Kịch bản lỗi phân quyền & quá tải (`403` / `429` / `Partial`):**
  - Tài khoản thành viên thường gọi endpoint quản trị `/api/admin/*` hoặc workspace khác bị chặn ở lớp `BusinessAccess` với mã **`403 Forbidden`**.
  - Gửi vượt ngưỡng `AuthPermitPerMinute` (`10 req/phút` mặc định trên policy `"accounts"`) hoặc ngưỡng **AWS WAFv2** (`1.500 req/5 phút` mỗi IP) tự động bị chặn với **`429 Too Many Requests`**.
  - Khi nguồn thu thập mạng xã hội trả `429` hoặc yêu cầu CAPTCHA, `SourceGovernor` ghi trạng thái `Partial` vào DB, giữ nguyên dữ liệu đã thu được và kích hoạt cooldown.
- **Xác nhận dữ liệu & migration trên RDS SQL Server:**
  - Tác vụ Fargate one-shot `--migrate` đã thực thi trọn vẹn **43 EF Core migrations** (`75` bảng gồm `Contents`, `Cases`, `Hangfire.*`) với `ExitCode = 0`.
  - Lệnh `GET /health/ready` truy vấn trực tiếp bảng `Contents` trên RDS trong Isolated DB Subnet qua chứng chỉ `global-bundle.pem` (`200 OK`), đồng thời trang `/admin/business` & CloudWatch `/ecs/brandtracker-staging` xác nhận Hangfire worker và Business tables hoạt động ổn định.

---

### 3. Giám sát CloudWatch Logs, CloudWatch Alarms, Amazon SNS & AWS Budgets

1. **CloudWatch Logs (`/ecs/brandtracker-staging`, lưu giữ 30 ngày):**
   Toàn bộ log của 4 thành phần được gom theo prefix `web`, `worker`, `sentiment` và `crawl`:
   ```powershell
   aws logs tail "/ecs/brandtracker-staging" --since 30m --region ap-southeast-1
   ```

   ![Amazon CloudWatch Log streams tại /ecs/brandtracker-staging hiển thị log từ web, worker và sentiment](/images/5-Workshop/deploy/12-cloudwatch-ecs-log-streams.jpg)
2. **CloudWatch Alarms & Amazon SNS (`AlertsTopic`):**
   - `brandtracker-<env>-alb-5xx`: kích hoạt khi `HTTPCode_Target_5XX_Count >= 10` trong 3 chu kỳ liên tiếp (3 × 60 giây).
   - `brandtracker-<env>-unhealthy-targets`: kích hoạt khi `UnHealthyHostCount >= 1` trong 2 chu kỳ (2 × 60 giây).
   - Kiểm tra nhận thông báo ngay bằng nút **Kiểm tra** trên thẻ **Amazon SNS** tại `/admin/cloud` hoặc qua CLI:
     ```powershell
     aws cloudwatch describe-alarms --alarm-name-prefix "brandtracker-staging" --region ap-southeast-1 `
       --query "MetricAlarms[*].{Alarm:AlarmName,State:StateValue,Metric:MetricName}" --output table
     ```
3. **AWS Budgets (`brandtracker-<env>-monthly-cost`):**
   - Theo dõi chi phí `ACTUAL` theo tháng và tự động gửi email qua SNS khi chạm ngưỡng **80%** và **100%** hạn mức `MonthlyBudgetUsd`.

---

### 4. Kiểm chứng Trực tiếp AI & Phễu 5 Tầng trong Admin Portal (`/admin`)

- **Bedrock Live Probe (0 trừ hạn mức khách hàng):** Trong `/admin/system-config`, bấm **Kiểm tra kết nối trực tiếp** xác minh kết nối **Amazon Bedrock Converse** (`ap-southeast-1`, độ trễ đo mẫu `520 ms`) và Vector Embedding (`185 ms`) qua **IAM Task Role / AWS Credentials**. *(Ảnh chụp bên dưới ghi nhận lượt Live Probe cấu hình thử nghiệm ban đầu với `Amazon Titan Text Embeddings V2` `512 chiều`, còn trên stack `brandtracker-staging` triển khai thực tế tại Singapore sử dụng `global.anthropic.claude-sonnet-4-6` và `cohere.embed-multilingual-v3` do Titan v2 chưa hỗ trợ tại `ap-southeast-1`)*:

![Kiểm tra kết nối trực tiếp Amazon Bedrock Converse & Titan Embeddings V2](/images/5-Workshop/evidence/bedrock-live-probe.png)

- **Mô phỏng Phễu 5 Tầng Pre-AI & Sidecar ONNX INT8 (`0 token trả phí`):** Kiểm thử trực tiếp bình luận tiếng Việt có nhiễu (`chấm hóng`, `tag 3 bạn nhận quà`), câu khen-chê đan xen (`Đóng gói đẹp nhưng giao hàng trễ 5 ngày...`) và lỗi thanh toán qua sidecar cục bộ trước khi đẩy lên Bedrock:

![Mô phỏng phễu lọc 5 tầng và sidecar ONNX INT8 trực tiếp](/images/5-Workshop/evidence/pipeline-5layer-onnx-simulator.png)

---

### 5. Tổng hợp Kết quả Kiểm thử Tự động (Quality Gates)

| Bộ kiểm thử / Công cụ | Kết quả xác nhận | Phạm vi kiểm chứng |
| --- | --- | --- |
| **`.NET 10 + SQL Server Integration`** | **1.033/1.033 passed (0 skipped, 0 failed)** | EF Migrations, Workspace C01/C02, Quota, Crawl/Recovery, CRM Intake, SES/Billing, AWS Container Credentials (`Run #46326676302`, 30/11) |
| **`Node / Playwright UI & Astryx QC`** | **UI Surfaces, Motion & Monitor (`62 states`) passed** | Metronic v8.2.0 Web Product & Metronic v9.5.0 Admin Portal (390px–1920px, Light/Dark, synthetic API fixtures) |
| **`Python Evaluation & Bridge`** | **62 Eval + 15 Bridge + 7 Quality passed** | Chấm bằng chứng tiếng Việt, split-leakage, hợp đồng Agent Reach HTTP gateway |
| **`ECS Rollout / Rollback Tests`** | **11/11 passed** (`test_ecs_rollout.py`) | Pin SHA-256 digest, `--migrate` gate, bỏ mảng `tags` rỗng, mất ACK, auto-rollback revision cũ |
| **`cfn-lint` & Security Audits** | **0 lỗi `cfn-lint`** · **0 NuGet/npm advisories** | Kiểm tra `cloudformation-commercial.yaml` (`ap-southeast-1`) và chuỗi dependency |
