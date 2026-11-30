---
title: "2-AZ CloudFormation Stack Deployment"
date: 2026-11-29
weight: 2
chapter: false
pre: " <b> 5.4.2. </b> "
---

### Step 1: Validate the IaC Template with `cfn-lint`

Validate all 1,172 lines of `infra/aws/cloudformation-commercial.yaml` against `ap-southeast-1` prior to deployment to guarantee **0 template/IAM errors**:

```powershell
cd D:\AWS\brand-tracker
cfn-lint -r ap-southeast-1 -t infra/aws/cloudformation-commercial.yaml
```

---

### Step 2: Deploy the Stack (`WebDesiredCount=0`, `WorkerDesiredCount=0`)

During initial provisioning:
- Set **`WebDesiredCount=0`** and **`WorkerDesiredCount=0`** so **Amazon RDS SQL Server**, **EFS Access Point**, and **Secrets Manager** finish initializing before application containers boot.
- Choose `$ENV_NAME = "staging"` (`sqlserver-ex` `db.t3.small` Single-AZ) or `"prod"` (`sqlserver-se` `db.m6i.large` Multi-AZ + dual NAT Gateways).
- Set `EnableCloudFront=false` when fronting the ALB + AWS WAF with **Cloudflare Proxy (Option A)**, or keep `true` for AWS CloudFront edge caching.

```powershell
cd D:\AWS\brand-tracker
$env:AWS_REGION = "ap-southeast-1"
$ENV_NAME   = "staging"              # Use "prod" for Multi-AZ SQL Server Standard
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
    throw "No image found in ECR repository $repo"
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

> **Confirm SNS Subscription & Budget Realism (`$BUDGET_USD`):** Open the **AWS Notifications** confirmation email sent to `$OPS_EMAIL` and click **Confirm subscription** to receive AWS Budgets (80%/100%) and CloudWatch Alarms (ALB 5xx / unhealthy targets). Note that running all 4 `staging` ECS tasks (`4.5 vCPU / 9 GiB` = `$199.65/mo`) + `db.t3.small` (`$48.78/mo`) + NAT + ALB + WAF continuously 24/7 consumes **~$330/month (~$11/day)** before credits/AI, whereas short-window testing or scaling crawl tasks down runs **~$30–$85/month** — use `$BUDGET_USD = 200` for intermittent testing or `350–400` for continuous 24/7 staging.

---

### Step 3: Inspect Stack Outputs

Once RDS creation finishes (~12–18 minutes), inspect the stack outputs (`AlbDnsName`, `ArtifactsBucketName`, `AlertsTopicArn`, `ClusterName`):

```powershell
aws cloudformation describe-stacks `
  --stack-name "brandtracker-$ENV_NAME" `
  --region ap-southeast-1 `
  --query "Stacks[0].Outputs" `
  --output table
```

![AWS CloudFormation stack brandtracker-staging in UPDATE_COMPLETE state](/images/5-Workshop/deploy/05-cloudformation-stack-complete.png)

![VPC Subnets console verifying Available subnets in the BrandTracker VPC](/images/5-Workshop/deploy/06-vpc-subnets-2az.png)
