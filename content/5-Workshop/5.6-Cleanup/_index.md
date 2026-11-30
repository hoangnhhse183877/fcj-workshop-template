---
title: "Clean-Up"
date: 2026-11-29
weight: 6
chapter: false
pre: " <b> 5.6. </b> "
---

### Important Notes Before Teardown

Because `infra/aws/cloudformation-commercial.yaml` sets `DeletionPolicy: Retain` on the **KMS Key**, **EFS FileSystem**, **4 Secrets Manager secrets**, and **CloudTrail Bucket** (and `DeletionPolicy: Snapshot` on **RDS SQL Server**), and because CloudFormation cannot delete non-empty S3 buckets, follow this 5-step sequence to remove all resources cleanly and prevent recurring charges.

---

### Step 1: Empty the S3 Buckets (`ArtifactsBucket` & `CloudTrailBucket`)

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

### Step 2: Delete the CloudFormation Stack (VPC, ALB, WAF, ECS, NAT Gateway, RDS)

```powershell
aws cloudformation delete-stack --stack-name $STACK_NAME --region $env:AWS_REGION
aws cloudformation wait stack-delete-complete --stack-name $STACK_NAME --region $env:AWS_REGION
Write-Host "Stack $STACK_NAME deleted cleanly." -ForegroundColor Green
```

---

### Step 3: Clean Up Retained & Snapshot Resources

If permanently decommissioning the workshop environment:

1. **Force-delete the 4 Secrets Manager Secrets:**
   ```powershell
   foreach ($s in @("app-secrets", "sentiment-secrets", "crawl-gateway-secrets", "origin-verify-secret")) {
     aws secretsmanager delete-secret --secret-id "/brandtracker/staging/$s" --force-delete-without-recovery --region ap-southeast-1 2>$null
   }
   ```
2. **Delete the Retained EFS FileSystem & RDS Final Snapshot:**
   In **AWS Console → EFS**, delete `brandtracker-staging-keys` (after mount targets are removed with the stack), and in **RDS → Snapshots**, remove the final snapshot created on DB deletion.
3. **Remove the Retained CloudTrail S3 Bucket:**
   ```powershell
   if ($TRAIL_BUCKET -and $TRAIL_BUCKET -ne "None") {
     aws s3 rb "s3://$TRAIL_BUCKET" --force --region ap-southeast-1
   }
   ```
4. **Schedule KMS CMK Deletion (`alias/brandtracker-staging`)** (AWS enforces a minimum 7-day waiting window):
   ```powershell
   $KEY_ID = (aws kms list-aliases --region ap-southeast-1 --query "Aliases[?AliasName=='alias/brandtracker-staging'].TargetKeyId | [0]" --output text).Trim()
   if ($KEY_ID -and $KEY_ID -ne "None") {
     aws kms schedule-key-deletion --key-id $KEY_ID --pending-window-in-days 7 --region ap-southeast-1
   }
   ```

---

### Step 4: Delete All 4 Amazon ECR Repositories

```powershell
foreach ($repo in @("brandtracker-web", "brandtracker-worker", "brandtracker-sentiment", "brandtracker-crawl-gateway")) {
  aws ecr delete-repository --repository-name $repo --force --region ap-southeast-1 2>$null
}
```

---

### Step 5: Remove Cloudflare DNS Records & ACM Certificate

1. Open **Cloudflare Dashboard → `zill.vn` → DNS → Records** and delete the `brandtracker` `CNAME` and ACM validation `CNAME` records.
2. Delete the ACM SSL certificate if no longer needed:
   ```powershell
   $CERT_ARN = (aws acm list-certificates --region ap-southeast-1 --query "CertificateSummaryList[?DomainName=='brandtracker.zill.vn'] | [0].CertificateArn" --output text).Trim()
   if ($CERT_ARN -and $CERT_ARN -ne "None") {
     aws acm delete-certificate --certificate-arn $CERT_ARN --region ap-southeast-1
   }
   ```

---

### Step 6: Post-Cleanup Billing Verification (Elastic IPs & Log Groups)

Run one final sweep to verify zero unassociated **Elastic IPs (`$3.60/mo`)**, log groups, or unexpected billing items remain after teardown:

```powershell
# Confirm no orphaned Elastic IPs remain from NAT Gateways
aws ec2 describe-addresses --region ap-southeast-1 --query "Addresses[*].{PublicIp:PublicIp,AllocationId:AllocationId,AssociationId:AssociationId}" --output table

# Optional: remove retained container log group if no longer needed
aws logs delete-log-group --log-group-name "/ecs/brandtracker-staging" --region ap-southeast-1 2>$null

# Inspect active AWS Budgets
$ACCOUNT_ID = (aws sts get-caller-identity --query Account --output text).Trim()
aws budgets describe-budgets --account-id $ACCOUNT_ID --query "Budgets[*].{Name:BudgetName,Limit:BudgetLimit.Amount}" --output table
```
