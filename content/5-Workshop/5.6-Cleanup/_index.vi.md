---
title: "Dọn dẹp tài nguyên"
date: 2026-11-29
weight: 6
chapter: false
pre: " <b> 5.6. </b> "
---

### Lưu ý quan trọng trước khi dọn dẹp

Template `infra/aws/cloudformation-commercial.yaml` đặt chính sách bảo vệ dữ liệu (`DeletionPolicy: Retain` cho **KMS Key**, **EFS FileSystem**, **4 Secrets Manager**, **CloudTrail Bucket** và `DeletionPolicy: Snapshot` cho **RDS SQL Server**). Ngoài ra, CloudFormation không thể tự xóa **S3 Bucket** nếu bucket còn dữ liệu. Vì vậy cần thực hiện đúng trình tự 5 bước dưới đây để dọn sạch hoàn toàn và không phát sinh chi phí ngoài ý muốn.

---

### Bước 1: Làm rỗng các S3 Bucket (`ArtifactsBucket` & `CloudTrailBucket`)

```powershell
$env:AWS_REGION = "ap-southeast-1"
$STACK_NAME = "brandtracker-staging"

$ARTIFACTS_BUCKET = (aws cloudformation describe-stacks --stack-name $STACK_NAME --region $env:AWS_REGION `
  --query "Stacks[0].Outputs[?OutputKey=='ArtifactsBucketName'] | [0].OutputValue" --output text).Trim()

$TRAIL_BUCKET = (aws cloudformation describe-stack-resources --stack-name $STACK_NAME --region $env:AWS_REGION `
  --logical-resource-id CloudTrailBucket --query "StackResources[0].PhysicalResourceId" --output text).Trim()

if ($ARTIFACTS_BUCKET -and $ARTIFACTS_BUCKET -ne "None") {
  aws s3 rm "s3://$ARTIFACTS_BUCKET" --recursive --region $env:AWS_REGION
}
if ($TRAIL_BUCKET -and $TRAIL_BUCKET -ne "None") {
  aws s3 rm "s3://$TRAIL_BUCKET" --recursive --region $env:AWS_REGION
}
```

---

### Bước 2: Xóa CloudFormation Stack (VPC, ALB, WAF, ECS, NAT Gateway, RDS)

```powershell
aws cloudformation delete-stack --stack-name $STACK_NAME --region $env:AWS_REGION
aws cloudformation wait stack-delete-complete --stack-name $STACK_NAME --region $env:AWS_REGION
Write-Host "Stack $STACK_NAME đã được xóa hoàn toàn." -ForegroundColor Green
```

---

### Bước 3: Dọn các Tài nguyên được giữ lại (`Retain / Snapshot`)

Nếu muốn hủy bỏ vĩnh viễn môi trường lab (không giữ bản sao lưu hoặc khóa mã hóa):

1. **Xóa 4 Secrets Manager Secrets** (xóa ngay không chờ kỳ khôi phục):
   ```powershell
   foreach ($s in @("app-secrets", "sentiment-secrets", "crawl-gateway-secrets", "origin-verify-secret")) {
     aws secretsmanager delete-secret --secret-id "/brandtracker/staging/$s" --force-delete-without-recovery --region ap-southeast-1 2>$null
   }
   ```
2. **Xóa Amazon EFS FileSystem (`brandtracker-staging-keys`) & RDS Final Snapshot:**
   Vào **AWS Console → EFS** xóa filesystem còn lại (sau khi Mount Targets đã bị xóa cùng stack), và vào **RDS → Snapshots** xóa snapshot tự động tạo khi xóa DB.
3. **Xóa CloudTrail S3 Bucket còn giữ lại** (`$TRAIL_BUCKET`):
   ```powershell
   if ($TRAIL_BUCKET -and $TRAIL_BUCKET -ne "None") {
     aws s3 rb "s3://$TRAIL_BUCKET" --force --region ap-southeast-1
   }
   ```
4. **Lên lịch xóa KMS CMK (`alias/brandtracker-staging`)** (thời gian chờ tối thiểu của AWS là 7 ngày):
   ```powershell
   $KEY_ID = (aws kms list-aliases --region ap-southeast-1 --query "Aliases[?AliasName=='alias/brandtracker-staging'].TargetKeyId | [0]" --output text).Trim()
   if ($KEY_ID -and $KEY_ID -ne "None") {
     aws kms schedule-key-deletion --key-id $KEY_ID --pending-window-in-days 7 --region ap-southeast-1
   }
   ```

---

### Bước 4: Xóa 4 Amazon ECR Repositories

```powershell
foreach ($repo in @("brandtracker-web", "brandtracker-worker", "brandtracker-sentiment", "brandtracker-crawl-gateway")) {
  aws ecr delete-repository --repository-name $repo --force --region ap-southeast-1 2>$null
}
```

---

### Bước 5: Thu hồi Bản ghi DNS Cloudflare & Chứng chỉ ACM

1. Vào **Cloudflare Dashboard → `zill.vn` → DNS → Records**, xóa bản ghi `CNAME` `brandtracker` và bản ghi `CNAME` xác thực ACM.
2. Xóa chứng chỉ ACM `brandtracker.zill.vn` nếu không sử dụng lại:
   ```powershell
   $CERT_ARN = (aws acm list-certificates --region ap-southeast-1 --query "CertificateSummaryList[?DomainName=='brandtracker.zill.vn'] | [0].CertificateArn" --output text).Trim()
   if ($CERT_ARN -and $CERT_ARN -ne "None") {
     aws acm delete-certificate --certificate-arn $CERT_ARN --region ap-southeast-1
   }
   ```

---

### Bước 6: Hậu kiểm Tài nguyên Ẩn Tránh Phát Sinh Chi Phí (EIP & Log Groups)

Kiểm tra lần cuối để đảm bảo không còn **Elastic IP unassociated (`$3,60/tháng`)**, CloudWatch Log Groups hay ngân sách sót lại sau khi xóa stack:

```powershell
# Kiểm tra Elastic IP còn sót sau khi xóa NAT Gateway
aws ec2 describe-addresses --region ap-southeast-1 --query "Addresses[*].{PublicIp:PublicIp,AllocationId:AllocationId,AssociationId:AssociationId}" --output table

# Xóa Log Group nếu muốn dọn sạch hoàn toàn lịch sử log
aws logs delete-log-group --log-group-name "/ecs/brandtracker-staging" --region ap-southeast-1 2>$null

# Kiểm tra các AWS Budgets còn lại
$ACCOUNT_ID = (aws sts get-caller-identity --query Account --output text).Trim()
aws budgets describe-budgets --account-id $ACCOUNT_ID --query "Budgets[*].{Name:BudgetName,Limit:BudgetLimit.Amount}" --output table
```
