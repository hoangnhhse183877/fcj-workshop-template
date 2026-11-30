---
title: "Cloudflare DNS, Admin Cloud Hub & GitHub OIDC"
date: 2026-11-29
weight: 4
chapter: false
pre: " <b> 5.4.4. </b> "
---

### Bước 1: Trỏ DNS `brandtracker.zill.vn` trên Cloudflare vào ALB (Phương án A)

Mở **Cloudflare Dashboard → domain `zill.vn` → DNS → Records → Add record**:
- **Type:** `CNAME`
- **Name:** `brandtracker` *(tạo tên miền `brandtracker.zill.vn`)*
- **Target:** Dán `AlbDnsName` từ Output của CloudFormation (dạng `brandt-LoadB-...ap-southeast-1.elb.amazonaws.com`).
- **Tùy chọn Proxy status:**
  - **`DNS only` (Mây xám ⬜):** Kết nối HTTPS đi thẳng vào AWS ALB + AWS WAF *(như cấu hình CNAME `brandtracker` đã minh họa ở Mục 5.4.1, đây cũng là chế độ đơn giản và đang hoạt động thực tế cho `https://brandtracker.zill.vn`)*.
  - **`Proxied` (Mây cam ☁️):** Nếu bật Proxy Cloudflare trước ALB, bắt buộc cấu hình thêm:
    1. **SSL/TLS → Overview:** Chọn **`Full (strict)`** để tránh lỗi vòng lặp chuyển hướng (`ERR_TOO_MANY_REDIRECTS`).
    2. **Caching → Cache Rules:** Tạo rule `URI Path starts with /api` **OR** `URI Path starts with /admin` → **`Bypass cache`**.
    3. **Transform Rules (tùy chọn khóa bypass ALB):** Đặt header `X-Origin-Verify` khớp với secret `/brandtracker/<env>/origin-verify-secret` trong Secrets Manager trước khi bật kiểm tra header trong Admin.

---

### Bước 2: Cấu hình 15 Dịch vụ AWS trên `/admin/cloud` (`Metronic v9.5.0`)

Đăng nhập tài khoản Admin, truy cập **`/admin/cloud`** để hoàn tất cấu hình runtime cho 15 dịch vụ tích hợp:

1. **Bảo mật biên & Rate Limit (`CloudFront CDN, AWS WAF & ALB Shield`):** Giữ `X-Origin-Verify` tắt khi dùng DNS-only hoặc bật khi đã cấu hình Transform Rule, và nâng `authPermitPerMinute` lên `50–60` nếu đi qua proxy dùng chung IP edge.
2. **Kết nối Cụm ECS Crawl Primary & Backup (`AWS Cloud Map`):**
   - Lấy Bearer Token trong Secrets Manager:
     ```powershell
     aws secretsmanager get-secret-value --secret-id "/brandtracker/staging/crawl-gateway-secrets" --query SecretString --output text --region ap-southeast-1
     ```
   - Điền **Primary Endpoint:** `http://crawl-primary.brandtracker.internal:8091/v1/execute` và **Backup Endpoint:** `http://crawl-backup.brandtracker.internal:8091/v1/execute`, dán `apiKey` → Lưu → Bấm **Kiểm tra**.
3. **Amazon Bedrock & Phễu 5 Tầng Pre-AI:** Chọn nhà cung cấp **Amazon Bedrock (Converse & Titan/Cohere)**, region `ap-southeast-1`, chế độ **IAM Task Role** (tự động dùng ECS Container Credentials) → Lưu & chạy **Live Probe**.
4. **Cảnh báo & Chi phí (`Amazon SNS`, `Amazon SES v2`, `AWS Budgets`):** Nhập `AlertsTopicArn`, xác nhận kết nối SNS, cấu hình `SES v2 HTTPS API (SigV4)` và thiết lập ngưỡng Hard-Stop ngân sách AI.
5. **Đăng nhập OAuth 2.0 PKCE & Thanh toán:** Nhập `PublicBaseUrl = https://brandtracker.zill.vn` nếu bật Google/GitHub OAuth, và cấu hình SePay/VNPay tại `/admin/plans` trước khi bật Checkout.

---

### Bước 3: Tự động hóa CI/CD Không Gián đoạn qua GitHub Actions OIDC

Workflow `.github/workflows/aws-deploy.yml` chạy theo chuỗi:
`quality-build.yml` → `sql-regression.yml` → `IAM OIDC` → `Build & Push 4 ECR Images theo SHA-256 Digest` → `python scripts/ecs_rollout.py`.

1. **Tạo OIDC Provider & Role trên AWS IAM:**
   - Thêm OpenID Connect Provider `https://token.actions.githubusercontent.com` với Audience `sts.amazonaws.com`.
   - Tạo IAM Role giới hạn trust policy vào repository `AwsStartup/brand-tracker`, cấp quyền push 4 kho ECR `brandtracker-*`, điều khiển ECS cluster `brandtracker-*` và `iam:PassRole` cho `EcsExecutionRole` / `EcsTaskRole`.
2. **Gắn Secret trên GitHub:** Trong **Settings → Environments (`staging` và `prod`)**, thêm secret **`AWS_DEPLOY_ROLE_ARN`**.
3. Từ nay mỗi lần merge vào `main` (hoặc kích hoạt `workflow_dispatch`), hệ thống tự kiểm thử toàn bộ, chạy `--migrate` an toàn và roll out bản mới mà không làm mất phiên đăng nhập nhờ EFS keyring.

![AWS IAM OpenID Connect Provider cho token.actions.githubusercontent.com](/images/5-Workshop/deploy/10-iam-oidc-github-provider.jpg)

![Chuỗi GitHub Actions Build, verify and deploy to ECS chạy thành công trên nhánh main](/images/5-Workshop/deploy/09-github-actions-ecs-deploy.png)
