---
title: "SQL Migration, Bootstrap Admin & ECS Scale-Up"
date: 2026-11-29
weight: 3
chapter: false
pre: " <b> 5.4.3. </b> "
---

### Step 1: Run One-Shot VPC Fargate Tasks for `--migrate` and `--bootstrap-admin`

Because **Amazon RDS SQL Server** resides in **Isolated DB Subnets** (`PubliclyAccessible: false`), schema migrations and initial admin creation execute inside Private App Subnets via one-shot ECS Fargate tasks, storing the initial bootstrap file safely on the shared **EFS** volume (`/app/state/dataprotection/admin-bootstrap.txt`):

```powershell
$env:AWS_REGION = "ap-southeast-1"
$ENV_NAME = "staging"   # Matches ENV_NAME from 5.4.2
$CLUSTER  = "brandtracker-$ENV_NAME"
$WEB_SVC  = "brandtracker-$ENV_NAME-web"

$SVC_JSON = aws ecs describe-services --cluster $CLUSTER --services $WEB_SVC --region $env:AWS_REGION | ConvertFrom-Json
$TASK_DEF = $SVC_JSON.services[0].taskDefinition
$NET_FILE = "$env:TEMP\bt-ecs-net.json"
[System.IO.File]::WriteAllText($NET_FILE, ($SVC_JSON.services[0].networkConfiguration | ConvertTo-Json -Compress -Depth 6))

# 1.1. Execute EF Core SQL Migration (--migrate)
$MIGRATE_FILE = "$env:TEMP\bt-ecs-migrate.json"
[System.IO.File]::WriteAllText($MIGRATE_FILE, '{"containerOverrides":[{"name":"web","command":["--migrate"]}]}')

$MIGRATE_TASK = (aws ecs run-task `
  --cluster $CLUSTER `
  --launch-type FARGATE `
  --task-definition $TASK_DEF `
  --network-configuration "file://$NET_FILE" `
  --overrides "file://$MIGRATE_FILE" `
  --query "tasks[0].taskArn" --output text --region $env:AWS_REGION).Trim()

aws ecs wait tasks-stopped --cluster $CLUSTER --tasks $MIGRATE_TASK --region $env:AWS_REGION
$MIGRATE_CODE = (aws ecs describe-tasks --cluster $CLUSTER --tasks $MIGRATE_TASK --query "tasks[0].containers[?name=='web'].exitCode | [0]" --output text --region $env:AWS_REGION).Trim()
Write-Host "Migration ExitCode: $MIGRATE_CODE (0 = Success)" -ForegroundColor Green
if ($MIGRATE_CODE -ne "0") { throw "Migration failed! Check CloudWatch Logs /ecs/brandtracker-$ENV_NAME." }

# 1.2. Bootstrap initial Admin account (--bootstrap-admin) onto EFS
$BOOT_FILE = "$env:TEMP\bt-ecs-bootstrap.json"
[System.IO.File]::WriteAllText($BOOT_FILE, '{"containerOverrides":[{"name":"web","command":["--bootstrap-admin"],"environment":[{"name":"Business__BootstrapFile","value":"/app/state/dataprotection/admin-bootstrap.txt"}]}]}')

$BOOT_TASK = (aws ecs run-task `
  --cluster $CLUSTER `
  --launch-type FARGATE `
  --task-definition $TASK_DEF `
  --network-configuration "file://$NET_FILE" `
  --overrides "file://$BOOT_FILE" `
  --query "tasks[0].taskArn" --output text --region $env:AWS_REGION).Trim()

aws ecs wait tasks-stopped --cluster $CLUSTER --tasks $BOOT_TASK --region $env:AWS_REGION
$BOOT_CODE = (aws ecs describe-tasks --cluster $CLUSTER --tasks $BOOT_TASK --query "tasks[0].containers[?name=='web'].exitCode | [0]" --output text --region $env:AWS_REGION).Trim()
Write-Host "Bootstrap Admin ExitCode: $BOOT_CODE (0 = Success)" -ForegroundColor Green
```

---

### Step 2: Scale Up Web and Worker ECS Services

Once both `Migration ExitCode` and `Bootstrap Admin ExitCode` equal `0`, re-deploy the stack parameters with steady-state task counts (`WebDesiredCount=1` for `staging` or `2` for `prod`, `WorkerDesiredCount=1`, `CrawlDesiredCount=1`):

```powershell
cd D:\AWS\brand-tracker
$env:AWS_REGION = "ap-southeast-1"
$ENV_NAME   = "staging"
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
    WebDesiredCount=$(if ($ENV_NAME -eq "prod") { 2 } else { 1 }) `
    WorkerDesiredCount=1 `
    CrawlDesiredCount=1 `
    EnableCloudFront=false `
    MonthlyBudgetUsd=$BUDGET_USD `
    AlertNotificationEmail=$OPS_EMAIL

aws cloudformation describe-stacks --stack-name $STACK_NAME --region $env:AWS_REGION `
  --query "Stacks[0].Outputs[?OutputKey=='AlbDnsName'] | [0].OutputValue" --output text
```

![Amazon ECS Cluster brandtracker-staging showing all 4 Active services](/images/5-Workshop/deploy/07-ecs-cluster-4-services.jpg)

![Amazon RDS SQL Server database brandtracker-staging-sqldatabase in Available state](/images/5-Workshop/deploy/08-rds-sqlserver-available.png)

---

### Step 3: Retrieve & Purge the Initial Admin Password on EFS

Once the `worker` task reaches `RUNNING` (`EcsTaskRole` includes `ssmmessages:*`), run two separate **ECS Exec** commands (because `ecs execute-command` does not spawn a shell to evaluate `&&`) to read and immediately purge the bootstrap file on EFS:

```powershell
$env:AWS_REGION = "ap-southeast-1"
$ENV_NAME = "staging"
$CLUSTER  = "brandtracker-$ENV_NAME"
$WORKER_SVC = "brandtracker-$ENV_NAME-worker"

aws ecs update-service --cluster $CLUSTER --service $WORKER_SVC --enable-execute-command --force-new-deployment --region $env:AWS_REGION | Out-Null
aws ecs wait services-stable --cluster $CLUSTER --services $WORKER_SVC --region $env:AWS_REGION
$WORKER_TASK = (aws ecs list-tasks --cluster $CLUSTER --service-name $WORKER_SVC --query "taskArns[0]" --output text --region $env:AWS_REGION).Trim()

# 1. Read the initial Admin credential
aws ecs execute-command --cluster $CLUSTER --task $WORKER_TASK --container worker --interactive `
  --command "cat /app/state/dataprotection/admin-bootstrap.txt" --region $env:AWS_REGION

# 2. Remove the temporary bootstrap file from EFS once copied
aws ecs execute-command --cluster $CLUSTER --task $WORKER_TASK --container worker --interactive `
  --command "rm -f /app/state/dataprotection/admin-bootstrap.txt" --region $env:AWS_REGION
```

> After signing in as `admin@brandtracker.local`, visit **`/account`** immediately to rotate the administrator password.
