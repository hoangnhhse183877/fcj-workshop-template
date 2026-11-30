---
title: "Triển khai Stack CloudFormation 2 AZ"
date: 2026-11-29
weight: 2
chapter: false
pre: " <b> 5.4.2. </b> "
---

### Bước 1: Kiểm tra tĩnh Template IaC với `cfn-lint`

Trước khi đẩy lên AWS, kiểm tra toàn bộ 1.172 dòng của `infra/aws/cloudformation-commercial.yaml` trên đúng region đích `ap-southeast-1` để đảm bảo **0 lỗi cấu trúc/IAM/resource**:

```powershell
cd D:\AWS\brand-tracker
cfn-lint -r ap-southeast-1 -t infra/aws/cloudformation-commercial.yaml
```

---

### Bước 2: Khởi tạo Stack CloudFormation (`WebDesiredCount=0`, `WorkerDesiredCount=0`)

Ở lần triển khai đầu tiên:
- Đặt **`WebDesiredCount=0`** và **`WorkerDesiredCount=0`** để AWS khởi tạo hoàn tất **Amazon RDS SQL Server**, **EFS Access Point** và **Secrets Manager** trước khi khởi chạy container web/worker (tránh crash loop khi bảng DB chưa được migrate).
- Chọn `$ENV_NAME = "staging"` (`sqlserver-ex` `db.t3.small` Single-AZ, tiết kiệm chi phí thử nghiệm) hoặc `"prod"` (`sqlserver-se` `db.m6i.large` Multi-AZ + 2 NAT Gateway).
- Đặt `EnableCloudFront=false` nếu dùng **Cloudflare Proxy (Phương án A)** trỏ thẳng vào AWS ALB + AWS WAF, hoặc giữ `EnableCloudFront=true` nếu dùng CloudFront làm lớp CDN biên của AWS.

```powershell
cd D:\AWS\brand-tracker
$env:AWS_REGION = "ap-southeast-1"
$ENV_NAME   = "staging"              # Đổi thành "prod" cho Multi-AZ SQL Server Standard
$OPS_EMAIL  = "truongdanhuyak@gmail.com"
$BUDGET_USD = 200
$STACK_NAME = "brandtracker-$ENV_NAME"

$ACCOUNT_ID = (aws sts get-caller-identity --query Account --output text).Trim()
$ECR_REGISTRY = "$ACCOUNT_ID.dkr.ecr.$env:AWS_REGION.amazonaws.com"
$CERT_ARN = (aws acm list-certificates --region $env:AWS_REGION --certificate-statuses ISSUED `
  --query "CertificateSummaryList[?DomainName=='brandtracker.zill.vn'] | [0].CertificateArn" --output text).Trim()

function Get-LatestEcrUri($comp) {
  $repo = "brandtracker-$comp"
  $digest = (aws ecr describe-images --repository-name $repo --region $env:AWS_REGION `
    --query "sort_by(imageDetails,& imagePushedAt)[-1].imageDigest" --output text).Trim()
  if ([string]::IsNullOrWhiteSpace($digest) -or $digest -eq "None") {
    throw "Không tìm thấy image trong ECR $repo"
  }
  return "$ECR_REGISTRY/${repo}@$digest"
}

aws cloudformation deploy `
  --region $env:AWS_REGION `
  --stack-name $STACK_NAME `
  --template-file infra/aws/cloudformation-commercial.yaml `
  --capabilities CAPABILITY_NAMED_IAM `
  --parameter-overrides `
    EnvironmentName=$ENV_NAME `
    WebImageUri=$(Get-LatestEcrUri "web") `
    WorkerImageUri=$(Get-LatestEcrUri "worker") `
    SentimentImageUri=$(Get-LatestEcrUri "sentiment") `
    CrawlGatewayImageUri=$(Get-LatestEcrUri "crawl-gateway") `
    CertificateArn=$CERT_ARN `
    WebDesiredCount=0 `
    WorkerDesiredCount=0 `
    CrawlDesiredCount=1 `
    EnableCloudFront=false `
    MonthlyBudgetUsd=$BUDGET_USD `
    AlertNotificationEmail=$OPS_EMAIL
```

> **Lưu ý xác nhận SNS & Ngân sách thực tế (`$BUDGET_USD`):** Sau khi CloudFormation tạo xong `AlertsTopic`, mở email `$OPS_EMAIL` bấm **Confirm subscription** trong thư **AWS Notifications** để kích hoạt nhận cảnh báo AWS Budgets (80% / 100%) và CloudWatch Alarms (ALB 5xx / UnHealthyHostCount). Lưu ý stack `staging` chạy đủ 4 ECS tasks (`4,5 vCPU / 9 GiB` = `199,65 USD/tháng`) + RDS `db.t3.small` (`48,78 USD/tháng`) + 1 NAT + ALB + WAF sẽ tiêu thụ **~330 USD/tháng (~11 USD/ngày)** nếu bật 24/7 (dù có AWS Free Tier Credit bù phần thực trả), trong khi test theo đợt ngắn hoặc tắt bớt crawl tốn khoảng **30 – 85 USD/tháng** — đặt `$BUDGET_USD = 200` khi test ngắn hạn hoặc `350–400` nếu vận hành liên tục cả tháng.

---

### Bước 3: Kiểm tra Outputs của Stack

Sau ~12–18 phút khi stack báo thành công, kiểm tra các giá trị `Outputs` (`AlbDnsName`, `ArtifactsBucketName`, `AlertsTopicArn`, `ClusterName`):

```powershell
aws cloudformation describe-stacks `
  --stack-name "brandtracker-$ENV_NAME" `
  --region ap-southeast-1 `
  --query "Stacks[0].Outputs" `
  --output table
```

Trên môi trường triển khai thực tế `brandtracker-staging`, CloudFormation trả về đủ 4 đầu ra: `AlbDnsName`, `ArtifactsBucketName`, `AlertsTopicArn` và `ClusterName` (`brandtracker-staging`).

![AWS CloudFormation stack brandtracker-staging đạt trạng thái UPDATE_COMPLETE](/images/5-Workshop/deploy/05-cloudformation-stack-complete.png)

![Màn hình VPC Subnets xác nhận khởi tạo subnet cho VPC của BrandTracker](/images/5-Workshop/deploy/06-vpc-subnets-2az.png)
