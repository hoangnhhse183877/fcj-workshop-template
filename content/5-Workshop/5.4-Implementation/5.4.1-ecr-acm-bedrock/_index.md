---
title: "ACM SSL, Bedrock & 4 ECR Images"
date: 2026-11-29
weight: 1
chapter: false
pre: " <b> 5.4.1. </b> "
---

### Step 1: Request & Validate the ACM SSL Certificate (`brandtracker.zill.vn`)

Open **PowerShell** in `D:\AWS\brand-tracker`, verify AWS CLI identity, and request the DNS-validated certificate in **`ap-southeast-1`**:

```powershell
cd D:\AWS\brand-tracker
$env:AWS_REGION = "ap-southeast-1"

$ACCOUNT_ID = (aws sts get-caller-identity --query Account --output text).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($ACCOUNT_ID)) {
  throw "AWS CLI not authenticated. Run 'aws configure' or 'aws sso login' first."
}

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

**Add the DNS Validation CNAME on Cloudflare (`zill.vn`):**
1. Open **Cloudflare Dashboard → `zill.vn` → DNS → Records → Add record** (`Type: CNAME`).
2. Paste the prefix before `.zill.vn` into `Name` and the ACM `Value` into `Target`.
3. Set Proxy status to **`DNS only` (Grey Cloud ⬜)** so AWS ACM can verify the CNAME.
4. Wait until status transitions to **`ISSUED`**:

```powershell
$env:AWS_REGION = "ap-southeast-1"
$CERT_ARN = (aws acm list-certificates --region $env:AWS_REGION `
  --query "CertificateSummaryList[?DomainName=='brandtracker.zill.vn'] | [0].CertificateArn" --output text).Trim()
aws acm wait certificate-validated --certificate-arn $CERT_ARN --region $env:AWS_REGION
Write-Host "ACM Certificate brandtracker.zill.vn is ISSUED!" -ForegroundColor Green
```

![ACM SSL Certificate for brandtracker.zill.vn in Issued state](/images/5-Workshop/deploy/01-acm-certificate-issued.png)

![Cloudflare DNS CNAME record in DNS only mode for brandtracker.zill.vn](/images/5-Workshop/deploy/02-cloudflare-dns-cname.png)

*(The Cloudflare screenshot above also shows the `brandtracker` `CNAME` record in **`DNS only`** mode targeting the ALB once Step 5.4.2 finishes).*

---

### Step 2: Enable Amazon Bedrock & Amazon SES (`ap-southeast-1`)

- **Amazon Bedrock & Service Quotas (`ap-southeast-1`):** Verify model access and check **AWS Service Quotas → Amazon Bedrock (`ap-southeast-1`)** for models active in Singapore inside `cloudformation-commercial.yaml`:
  - Extraction & synthesis: `global.anthropic.claude-sonnet-4-6`, `global.anthropic.claude-haiku-4-5-20251001-v1:0`, or `apac.amazon.nova-pro-v1:0`
  - Vector Embeddings: `cohere.embed-multilingual-v3` or `global.cohere.embed-v4:0` *(note: `amazon.titan-embed-text-v2:0` is unavailable in `ap-southeast-1`, and new AWS accounts with Bedrock quota `0` must request a Tokens/Requests per minute increase in Service Quotas)*
- **Amazon SES (`ap-southeast-1`, optional):** Verify `zill.vn` with 3 `DNS only` DKIM CNAMEs on Cloudflare and request Production Access to exit SES Sandbox for outbound transactional email.

---

### Step 3: Create 4 Amazon ECR Repositories & Push Container Images

To enforce strict SQL Server TLS verification on AWS RDS (`Encrypt=True`), both `Dockerfile.web` and `Dockerfile.worker` import the official **AWS RDS Global CA bundle (`global-bundle.pem`)** into the Linux trust store at image build time:

```dockerfile
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl && \
    curl -fsSL --retry 3 https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem -o /tmp/rds-global-bundle.pem && \
    awk 'BEGIN{c=0} /BEGIN CERTIFICATE/{c++; f=sprintf("/usr/local/share/ca-certificates/aws-rds-%03d.crt", c)} f{print > f} /END CERTIFICATE/{close(f); f=""}' /tmp/rds-global-bundle.pem && \
    rm -f /tmp/rds-global-bundle.pem && \
    update-ca-certificates
```

With **Docker Desktop** running, create the 4 ECR repositories (`scanOnPush=true`, `AES256`) and push all 4 images:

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
  if ($LASTEXITCODE -ne 0) { throw "Docker build failed for $comp" }
  docker push $taggedImage
  if ($LASTEXITCODE -ne 0) { throw "Docker push failed for $comp" }
  Write-Host "OK: brandtracker-${comp}:$TAG" -ForegroundColor Green
}
```

![Four private Amazon ECR repositories provisioned in ap-southeast-1](/images/5-Workshop/deploy/03-ecr-repositories.png)

![Image tags and SHA-256 digests pushed into brandtracker-web](/images/5-Workshop/deploy/04-ecr-web-image-digests.png)
