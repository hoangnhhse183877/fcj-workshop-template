---
title: "Live Product Demo & Evidence"
date: 2026-11-29
weight: 7
chapter: false
pre: " <b> 5.7. </b> "
---

### 1. Source Repository, Target Domain & Demo Links

- **Source Code Repository (GitHub):** [https://github.com/AwsStartup/brand-tracker](https://github.com/AwsStartup/brand-tracker) *(Private team repository; student access confirmed by screenshots on November 30, 2026. Evaluators require authorization from the repository owners. The public report and product demonstration remain separate from private source access.)*
- **Live Deployed Domain (Cloudflare DNS-only → AWS ALB):** [https://brandtracker.zill.vn](https://brandtracker.zill.vn) *(ACM SSL certificate is `ISSUED`, Cloudflare `CNAME` resolves directly to the AWS ALB in `DNS only` mode, and `https://brandtracker.zill.vn/health/ready` returns `200 OK` with `{"status":"ready"}`).*
- **Demo Walkthrough Video (YouTube):** [https://www.youtube.com/watch?v=rbqkBkpI2aI](https://www.youtube.com/watch?v=rbqkBkpI2aI) *(End-to-end walkthrough recording covering Multi-Platform Collection → 5-Layer ONNX Filter → Amazon Bedrock + Guardrails → Native CRM Kanban & AWS Service Hub `/admin/cloud`).*

---

### 2. Deployed AWS Resource Inventory (`ap-southeast-1`)

| AWS Component | Provisioned Resource (`brandtracker-staging`) | Verified Status |
| --- | --- | --- |
| **CloudFormation Stack** | `brandtracker-staging` | `UPDATE_COMPLETE` |
| **Amazon ECR (4 Repos)** | `brandtracker-web`, `brandtracker-worker`, `brandtracker-sentiment`, `brandtracker-crawl-gateway` | Created & images pushed |
| **Amazon ECS Services (4)** | `brandtracker-staging-web`, `-worker`, `-crawl-primary`, `-crawl-backup` | `Desired = 1 / Running = 1` (`ACTIVE`) |
| **Application Load Balancer** | `brandt-LoadB-...ap-southeast-1.elb.amazonaws.com` (Target port `8080`) | `healthy` · `/health/ready` `200 OK` |
| **ACM SSL Certificate** | `brandtracker.zill.vn` (`ap-southeast-1`) | `ISSUED` |
| **Amazon RDS SQL Server** | `brandtracker-staging-sqldatabase-...` (`sqlserver-ex`, `db.t3.small`) | `available` |
| **Amazon S3 & SNS** | `brandtracker-staging-artifactsbucket-...`, `brandtracker-staging-ops-alerts` | Provisioned via IaC |

---

### 3. Production UI & AWS Control Hub Screenshots

#### 3.1. 15-Service AWS Control Hub (`/admin/cloud` – Metronic v9.5.0)
Enables operators to toggle services, run live probes, review 6 production-readiness recommendations (Multi-AZ RDS, Crawl Primary/Backup, CloudFront + WAF, CloudTrail + Budgets + SES), and archive architecture snapshots to **Amazon S3**:

![15-Service AWS Control Hub in Metronic v9.5.0 Admin Portal](/images/5-Workshop/evidence/aws-service-hub-15-services.png)

![AWS Architecture Recommendations & S3 Snapshot Export](/images/5-Workshop/evidence/aws-architecture-s3-snapshot.png)

#### 3.2. Customer Web Product (`Metronic v8.2.0 Demo 10`)
- **Brand Directory (`/brands`)** tracking coverage across 5 social platforms and open CRM issues:

![BrandTracker Brand Directory in Web Product](/images/5-Workshop/evidence/web-brands-directory.png)

- **Issue Radar & 1-Click AI Insight (`/explore`)** surfacing recurring pain points with verbatim citations, 3-horizon playbooks, and 1-click CRM promotion:

![BrandTracker Issue Radar & 1-Click Quick Insight](/images/5-Workshop/evidence/web-explore-issue-radar.png)

- **Native CRM 4-Stage Kanban Board (`/crm`)** closing the loop from social feedback to tracked improvement actions and resolution:

![BrandTracker Native CRM 4-Stage Kanban Board](/images/5-Workshop/evidence/web-crm-kanban.png)
