---
title: "Cloudflare DNS, Admin Cloud Hub & GitHub OIDC"
date: 2026-11-29
weight: 4
chapter: false
pre: " <b> 5.4.4. </b> "
---

### Step 1: Point `brandtracker.zill.vn` on Cloudflare to the ALB (Option A)

In **Cloudflare Dashboard → `zill.vn` → DNS → Records → Add record**:
- **Type:** `CNAME`
- **Name:** `brandtracker` *(resolves to `brandtracker.zill.vn`)*
- **Target:** Paste `AlbDnsName` from the CloudFormation stack outputs (`brandt-LoadB-...ap-southeast-1.elb.amazonaws.com`).
- **Proxy Mode:**
  - **`DNS only` (Grey Cloud ⬜):** Traffic flows directly over HTTPS to AWS ALB + AWS WAF *(as shown in the `brandtracker` CNAME screenshot in Section 5.4.1, currently live for `https://brandtracker.zill.vn`)*.
  - **`Proxied` (Orange Cloud ☁️):** If enabling Cloudflare CDN/DDoS Proxy, configure three mandatory rules:
    1. **SSL/TLS → Overview:** Set **`Full (strict)`** to prevent `ERR_TOO_MANY_REDIRECTS` redirect loops.
    2. **Caching → Cache Rules:** Bypass cache when `URI Path starts with /api` **OR** `URI Path starts with /admin`.
    3. **Transform Rules (optional ALB origin lock):** Inject header `X-Origin-Verify` matching `/brandtracker/<env>/origin-verify-secret` from Secrets Manager before enforcing origin verification in Admin.

---

### Step 2: Configure All 15 AWS Services in `/admin/cloud` (`Metronic v9.5.0`)

Sign in as Admin and open **`/admin/cloud`** to wire and probe the runtime services:

1. **Edge & Rate Limiting (`CloudFront CDN, AWS WAF & ALB Shield`):** Keep `X-Origin-Verify` disabled under `DNS only` or enable it after setting up the Cloudflare Transform Rule, and raise `authPermitPerMinute` to `50–60` behind shared proxy edge IPs.
2. **ECS Crawl Primary & Backup Cluster (`AWS Cloud Map`):**
   - Fetch the gateway API key from Secrets Manager:
     ```powershell
     aws secretsmanager get-secret-value --secret-id "/brandtracker/staging/crawl-gateway-secrets" --query SecretString --output text --region ap-southeast-1
     ```
   - Enter **Primary Endpoint:** `http://crawl-primary.brandtracker.internal:8091/v1/execute` and **Backup Endpoint:** `http://crawl-backup.brandtracker.internal:8091/v1/execute`, save the key, and run **Test**.
3. **Amazon Bedrock & 5-Layer Pre-AI Pipeline:** Select **Amazon Bedrock (Converse & Titan/Cohere)** in `ap-southeast-1` using **IAM Task Role** mode (temporary ECS Container Credentials) and run **Live Probe**.
4. **Alerts & Budget Guardrails (`Amazon SNS`, `Amazon SES v2`, `AWS Budgets`):** Bind `AlertsTopicArn`, verify SNS test notifications, configure `Amazon SES v2 HTTPS API (SigV4)`, and set daily/monthly AI hard-stop caps.
5. **OAuth 2.0 PKCE & Billing:** Set `PublicBaseUrl = https://brandtracker.zill.vn` for Google/GitHub login and configure SePay/VNPay gateways in `/admin/plans` before enabling public checkout.

---

### Step 3: Automate Zero-Downtime CI/CD with GitHub Actions OIDC

The `.github/workflows/aws-deploy.yml` pipeline enforces:
`quality-build.yml` → `sql-regression.yml` → `IAM OIDC` → `Build & Push 4 Digest-Pinned ECR Images` → `python scripts/ecs_rollout.py`.

1. **Create the OIDC Provider & IAM Role:**
   - Register OpenID Connect Provider `https://token.actions.githubusercontent.com` (`Audience: sts.amazonaws.com`).
   - Create an IAM Role scoped to `AwsStartup/brand-tracker` granting push access to `brandtracker-*` ECR repos, ECS cluster control for `brandtracker-*`, and `iam:PassRole` on `EcsExecutionRole` / `EcsTaskRole`.
2. **Add GitHub Environment Secret:** Under **Settings → Environments (`staging` and `prod`)**, store **`AWS_DEPLOY_ROLE_ARN`**.
3. Every subsequent push to `main` (or manual `workflow_dispatch`) validates all suites, gates on `--migrate`, rolls out updated digests with zero session loss (backed by the EFS keyring), and records `ecs-release.json`.

![AWS IAM OpenID Connect Provider for token.actions.githubusercontent.com](/images/5-Workshop/deploy/10-iam-oidc-github-provider.jpg)

![GitHub Actions Build, verify and deploy to ECS workflow runs passing on main](/images/5-Workshop/deploy/09-github-actions-ecs-deploy.png)
