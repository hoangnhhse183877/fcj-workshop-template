---
title: "Testing & Validation (Logs, Metrics, Alerts)"
date: 2026-11-29
weight: 5
chapter: false
pre: " <b> 5.5. </b> "
---

### 1. Verifying CloudFormation Stack, ECS Tasks & ALB Health Checks

After completing deployment in `ap-southeast-1`, inspect the CloudFormation stack status, all 4 ECS Fargate services, and ALB Target Group health (`/health/ready`):

```powershell
$env:AWS_REGION = "ap-southeast-1"
$ENV_NAME = "staging"
$CLUSTER  = "brandtracker-$ENV_NAME"

# 1. Verify Stack & ECS Services
aws cloudformation describe-stacks --stack-name $CLUSTER --region $env:AWS_REGION `
  --query "Stacks[0].{Name:StackName,Status:StackStatus}" --output table

aws ecs describe-services --cluster $CLUSTER `
  --services "$CLUSTER-web" "$CLUSTER-worker" "$CLUSTER-crawl-primary" "$CLUSTER-crawl-backup" `
  --region $env:AWS_REGION `
  --query "services[*].{Service:serviceName,Desired:desiredCount,Running:runningCount,Status:status}" --output table

# 2. Verify ALB Target Group Health (/health/ready on port 8080)
$ALB_ARN = (aws elbv2 describe-load-balancers --region $env:AWS_REGION `
  --query "LoadBalancers[?contains(LoadBalancerName,'brandt')].LoadBalancerArn | [0]" --output text).Trim()
$TG_ARN = (aws elbv2 describe-target-groups --load-balancer-arn $ALB_ARN --region $env:AWS_REGION `
  --query "TargetGroups[0].TargetGroupArn" --output text).Trim()
aws elbv2 describe-target-health --target-group-arn $TG_ARN --region $env:AWS_REGION `
  --query "TargetHealthDescriptions[*].{Port:Target.Port,State:TargetHealth.State,Reason:TargetHealth.Reason}" --output table
```

**Observed results on `brandtracker-staging`:**
- CloudFormation stack `brandtracker-staging`: **`UPDATE_COMPLETE`**
- All 4 ECS Fargate Services (`web`, `worker`, `crawl-primary`, `crawl-backup`): **`Desired = 1 / Running = 1` (`ACTIVE`)**
- RDS SQL Server Express (`db.t3.small`): **`available`**
- ALB Target Group (`port 8080`): **`healthy`**
- HTTPS probe using the issued `brandtracker.zill.vn` ACM certificate: `/health/ready` returned `{"status":"ready"}` (`200 OK`), and `/` returned **`HTTP 200`**.

![EC2 Load Balancers console confirming BrandTracker Application Load Balancer is Active](/images/5-Workshop/deploy/11-alb-load-balancer-active.png)

---

### 2. API (`cURL`) Testing, Negative/Error Scenarios & RDS Database Verification

Run live requests against `https://brandtracker.zill.vn` to verify healthy readiness, live RDS SQL Server connectivity, and negative/security error handling:

```powershell
# 2.1. Health & live TLS query against Amazon RDS SQL Server (ProblemDbContext)
curl.exe -s -i https://brandtracker.zill.vn/health/live
# Observed: HTTP/1.1 200 OK -> {"status":"live"}

curl.exe -s -i https://brandtracker.zill.vn/health/ready
# Observed: HTTP/1.1 200 OK -> {"status":"ready"} (queries Contents table on RDS)

# 2.2. ERROR Case 1: Unauthenticated API call (expect 401 Unauthorized)
curl.exe -s -i https://brandtracker.zill.vn/api/status
# Observed: HTTP/1.1 401 Unauthorized -> {"status":401,"title":"Vui lòng đăng nhập để tiếp tục."}

# 2.3. ERROR Case 2: POST missing Anti-Forgery CSRF token (expect 400 Bad Request)
curl.exe -s -i -X POST -H "Content-Type: application/json" -d "{}" https://brandtracker.zill.vn/api/account/login
# Observed: HTTP/1.1 400 Bad Request -> {"status":400,"title":"Phiên xác nhận đã hết hạn. Hãy tải lại trang."}
```

- **Authorization, Rate-Limit & Crawl Error Scenarios (`403` / `429` / `Partial`):**
  - Standard member sessions requesting `/api/admin/*` or unauthorized workspaces receive **`403 Forbidden`** from `BusinessAccess`.
  - Exceeding `AuthPermitPerMinute` (`10 req/min` default on the `"accounts"` rate-limiter policy) or the **AWS WAFv2** edge limit (`1,500 req/5-min` per IP) triggers **`429 Too Many Requests`**.
  - When upstream social platforms rate-limit (`429`) or challenge with CAPTCHA, `SourceGovernor` commits already-collected posts cleanly as `Partial` and applies a cooldown window.
- **RDS Database & Migration Verification:**
  - The one-shot `--migrate` ECS task completed **43 EF Core migrations** (`75` tables including `Contents`, `Cases`, and `Hangfire.*`) with `ExitCode = 0`.
  - `GET /health/ready` executes a live EF Core query against `Contents` over TLS (`global-bundle.pem`) inside the Isolated DB Subnet (`200 OK`), while `/admin/business` and CloudWatch `/ecs/brandtracker-staging` verify continuous Hangfire job persistence.

---

### 3. CloudWatch Logs, CloudWatch Alarms, Amazon SNS & AWS Budgets

1. **CloudWatch Logs (`/ecs/brandtracker-staging`, 30-day retention):**
   Stream consolidated container logs across `web`, `worker`, `sentiment`, and `crawl`:
   ```powershell
   aws logs tail "/ecs/brandtracker-staging" --since 30m --region ap-southeast-1
   ```

   ![Amazon CloudWatch Log streams under /ecs/brandtracker-staging showing live web, worker, and sentiment logs](/images/5-Workshop/deploy/12-cloudwatch-ecs-log-streams.jpg)
2. **CloudWatch Alarms & Amazon SNS (`AlertsTopic`):**
   - `brandtracker-<env>-alb-5xx`: triggers when `HTTPCode_Target_5XX_Count >= 10` across 3 consecutive 60-second periods.
   - `brandtracker-<env>-unhealthy-targets`: triggers when `UnHealthyHostCount >= 1` across 2 consecutive 60-second periods.
   - Inspect alarm states via CLI or trigger a test notification directly from `/admin/cloud`:
     ```powershell
     aws cloudwatch describe-alarms --alarm-name-prefix "brandtracker-staging" --region ap-southeast-1 `
       --query "MetricAlarms[*].{Alarm:AlarmName,State:StateValue,Metric:MetricName}" --output table
     ```
3. **AWS Budgets (`brandtracker-<env>-monthly-cost`):**
   - Tracks monthly `ACTUAL` spend and publishes SNS alerts at **80%** and **100%** of `MonthlyBudgetUsd`.

---

### 4. Live AI Probe & 5-Layer Simulator Validation in Admin Portal (`/admin`)

- **Bedrock Live Probe (0 user quota deducted):** Inside `/admin/system-config`, running **Live Probe** confirms **Amazon Bedrock Converse** (`ap-southeast-1`, sample latency `520 ms`) and Vector Embedding (`185 ms`) authenticated via **IAM Task Role / AWS Credentials**. *(The Admin UI screenshot below captures the earlier `Amazon Titan Text Embeddings V2` `512-dim` test probe, whereas the live Singapore `brandtracker-staging` deployment runs `global.anthropic.claude-sonnet-4-6` and `cohere.embed-multilingual-v3` since Titan v2 is unavailable in `ap-southeast-1`)*:

![Live Probe for Amazon Bedrock Converse & Titan Embeddings V2](/images/5-Workshop/evidence/bedrock-live-probe.png)

- **Real-Time 5-Layer Pre-AI & Local ONNX INT8 Simulator (`0 paid tokens`):** Validates Vietnamese social noise pruning, mixed sentiment clause detection, and issue matching locally prior to invoking Bedrock:

![Real-Time 5-Layer Filter and Local ONNX INT8 Simulator](/images/5-Workshop/evidence/pipeline-5layer-onnx-simulator.png)

---

### 5. Automated Quality Gates Summary

| Test / Validation Suite | Observed Result | Verified Coverage |
| --- | --- | --- |
| **`.NET 10 + SQL Server Integration`** | **1,033/1,033 passed (0 skipped, 0 failed)** | EF Migrations, Workspace C01/C02, Quota, Crawl/Recovery, CRM Intake, SES/Billing, AWS Container Credentials (`Run #46326676302`, 11/30) |
| **`Node / Playwright UI & Astryx QC`** | **UI Surfaces, Motion & Monitor (`62 states`) passed** | Metronic v8.2.0 Web Product & Metronic v9.5.0 Admin Portal (390px–1920px, Light/Dark, synthetic API fixtures) |
| **`Python Evaluation & Bridge`** | **62 Eval + 15 Bridge + 7 Quality passed** | Vietnamese evidence scoring, split-leakage checks, Agent Reach gateway contract |
| **`ECS Rollout / Rollback Tests`** | **11/11 passed** (`test_ecs_rollout.py`) | SHA-256 digest pinning, `--migrate` exit-0 gate, empty `tags` omission, lost ACK handling, auto-rollback |
| **`cfn-lint` & Dependency Audits** | **0 `cfn-lint` errors** · **0 NuGet/npm advisories** | Static validation of `cloudformation-commercial.yaml` (`ap-southeast-1`) and supply chain |
