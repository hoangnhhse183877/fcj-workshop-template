---
title: "SSL ACM, Bedrock & 4 Image trên ECR"
date: 2026-11-29
weight: 1
chapter: false
pre: " <b> 5.4.1. </b> "
---

### Bước 1: Đăng nhập AWS CLI & Xin chứng chỉ SSL ACM (`brandtracker.zill.vn`)

Mở **PowerShell** tại thư mục gốc `D:\AWS\brand-tracker` và chạy khối lệnh kiểm tra danh tính AWS + yêu cầu cấp chứng chỉ SSL trong region **`ap-southeast-1`**:

```powershell
cd D:\AWS\brand-tracker
$env:AWS_REGION = "ap-southeast-1"

$ACCOUNT_ID = (aws sts get-caller-identity --query Account --output text).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($ACCOUNT_ID)) {
  throw "Chưa đăng nhập AWS CLI. Hãy chạy 'aws configure' hoặc 'aws sso login' trước."
}
Write-Host "Account AWS: <verified> | Region: $env:AWS_REGION" -ForegroundColor Green

$CERT_ARN = (aws acm list-certificates --region $env:AWS_REGION `
  --query "CertificateSummaryList[?DomainName=='brandtracker.zill.vn'] | [0].CertificateArn" --output text).Trim()

if ([string]::IsNullOrWhiteSpace($CERT_ARN) -or $CERT_ARN -eq "None") {
  $CERT_ARN = (aws acm request-certificate `
    --region $env:AWS_REGION `
    --domain-name "brandtracker.zill.vn" `
    --validation-method DNS `
    --query CertificateArn --output text).Trim()
}

Start-Sleep -Seconds 3
aws acm describe-certificate --certificate-arn $CERT_ARN --region $env:AWS_REGION `
  --query "Certificate.{Status:Status,DomainValidationOptions:DomainValidationOptions[0].ResourceRecord}" --output json
```

**Xác thực DNS trên Cloudflare (`zill.vn`):**
1. Vào **Cloudflare Dashboard → `zill.vn` → DNS → Records → Add record** (`Type: CNAME`).
2. Nhập `Name` là phần tiền tố trước `.zill.vn` (ví dụ `_abc123.brandtracker`) và `Target` là giá trị `Value` từ ACM.
3. Chuyển Proxy status sang **`DNS only` (Mây xám ⬜)** — bắt buộc để AWS xác thực được bản ghi CNAME.
4. Chờ chứng chỉ chuyển sang trạng thái **`ISSUED`**:

```powershell
$env:AWS_REGION = "ap-southeast-1"
$CERT_ARN = (aws acm list-certificates --region $env:AWS_REGION `
  --query "CertificateSummaryList[?DomainName=='brandtracker.zill.vn'] | [0].CertificateArn" --output text).Trim()
aws acm wait certificate-validated --certificate-arn $CERT_ARN --region $env:AWS_REGION
Write-Host "Chứng chỉ SSL brandtracker.zill.vn đã ISSUED!" -ForegroundColor Green
```

![Chứng chỉ SSL ACM brandtracker.zill.vn đạt trạng thái Issued](/images/5-Workshop/deploy/01-acm-certificate-issued.png)

![Cấu hình bản ghi CNAME DNS only trên Cloudflare cho brandtracker.zill.vn](/images/5-Workshop/deploy/02-cloudflare-dns-cname.png)

*(Hình trên đồng thời minh họa bản ghi `CNAME` `brandtracker` ở chế độ **`DNS only`** trên Cloudflare trỏ về ALB sau khi hoàn tất Bước 5.4.2).*

---

### Bước 2: Kích hoạt Amazon Bedrock & Amazon SES (`ap-southeast-1`)

- **Amazon Bedrock & Service Quotas (`ap-southeast-1`):** Kiểm tra quyền model và mở **AWS Service Quotas → Amazon Bedrock (`ap-southeast-1`)** cho các model hoạt động thực tế tại region Singapore trong `cloudformation-commercial.yaml`:
  - Phân tích & tổng hợp: `global.anthropic.claude-sonnet-4-6`, `global.anthropic.claude-haiku-4-5-20251001-v1:0` hoặc `apac.amazon.nova-pro-v1:0`
  - Vector Embedding: `cohere.embed-multilingual-v3` hoặc `global.cohere.embed-v4:0` *(lưu ý: `amazon.titan-embed-text-v2:0` không khả dụng tại `ap-southeast-1`, và nếu tài khoản AWS mới có hạn mức Bedrock `0` cần gửi yêu cầu tăng Tokens/Requests per minute trên Service Quotas)*
- **Amazon SES (`ap-southeast-1` — tùy chọn gửi mail):** Xác thực domain `zill.vn` bằng 3 bản ghi `CNAME` DKIM ở chế độ **DNS only** trên Cloudflare và yêu cầu Production Access để thoát Sandbox khi gửi email thông báo.

---

### Bước 3: Tạo 4 Kho Amazon ECR & Build/Push 4 Container Images

Trước khi build container chạy trên AWS RDS SQL Server, các Dockerfile (`Dockerfile.web`, `Dockerfile.worker`) đã được tích hợp sẵn chứng chỉ **AWS RDS Global CA (`global-bundle.pem`)** vào `ca-certificates` hệ thống để kết nối TLS nghiêm ngặt (`Encrypt=True`) tới RDS mà không lỗi tin cậy chứng chỉ:

```dockerfile
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl && \
    curl -fsSL --retry 3 https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem -o /tmp/rds-global-bundle.pem && \
    awk 'BEGIN{c=0} /BEGIN CERTIFICATE/{c++; f=sprintf("/usr/local/share/ca-certificates/aws-rds-%03d.crt", c)} f{print > f} /END CERTIFICATE/{close(f); f=""}' /tmp/rds-global-bundle.pem && \
    rm -f /tmp/rds-global-bundle.pem && \
    update-ca-certificates
```

Chạy khối lệnh sau (khi **Docker Desktop** đang chạy) để tạo 4 kho ECR (bật `scanOnPush=true` & `AES256`) và đẩy 4 image khởi đầu:

```powershell
cd D:\AWS\brand-tracker
$env:AWS_REGION = "ap-southeast-1"
$ACCOUNT_ID = (aws sts get-caller-identity --query Account --output text).Trim()
$ECR_REGISTRY = "$ACCOUNT_ID.dkr.ecr.$env:AWS_REGION.amazonaws.com"

foreach ($repo in @("brandtracker-web", "brandtracker-worker", "brandtracker-sentiment", "brandtracker-crawl-gateway")) {
  aws ecr describe-repositories --repository-names $repo --region $env:AWS_REGION 2>$null | Out-Null
  if ($LASTEXITCODE -ne 0) {
    aws ecr create-repository `
      --repository-name $repo `
      --image-scanning-configuration scanOnPush=true `
      --encryption-configuration encryptionType=AES256 `
      --region $env:AWS_REGION | Out-Null
  }
}

aws ecr get-login-password --region $env:AWS_REGION | docker login --username AWS --password-stdin $ECR_REGISTRY

$TAG = "init-$(Get-Date -Format 'yyyyMMddHHmm')"
foreach ($comp in @("web", "worker", "sentiment", "crawl-gateway")) {
  $taggedImage = "$ECR_REGISTRY/brandtracker-${comp}:$TAG"
  docker build -f "infra/docker/Dockerfile.$comp" -t $taggedImage .
  if ($LASTEXITCODE -ne 0) { throw "Docker build thất bại tại $comp" }
  docker push $taggedImage
  if ($LASTEXITCODE -ne 0) { throw "Docker push thất bại tại $comp" }
  Write-Host "OK: brandtracker-${comp}:$TAG" -ForegroundColor Green
}
```

![Danh sách 4 kho lưu trữ Amazon ECR của BrandTracker tại ap-southeast-1](/images/5-Workshop/deploy/03-ecr-repositories.png)

![Image tag và SHA-256 digest đã push trong kho brandtracker-web](/images/5-Workshop/deploy/04-ecr-web-image-digests.png)
