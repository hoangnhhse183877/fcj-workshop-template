---
title: "Step-by-Step Lab Guide"
date: 2026-11-29
weight: 4
chapter: false
pre: " <b> 5.4. </b> "
---

This lab guide walks step by step through deploying **BrandTracker** onto AWS (`ap-southeast-1`) following `docs/operations/aws-deployment-guide.vi.md` and `infra/aws/cloudformation-commercial.yaml`:

1. **[5.4.1. ACM SSL Certificate, Amazon Bedrock/SES & 4 Amazon ECR Images](5.4.1-ecr-acm-bedrock/)** — Request and validate the ACM certificate for `brandtracker.zill.vn`, enable Bedrock/SES access, and build/push all 4 container images (`web`, `worker`, `sentiment`, `crawl-gateway`) pre-configured with the **AWS RDS Global CA bundle (`global-bundle.pem`)**.
2. **[5.4.2. cfn-lint Validation & 2-AZ CloudFormation Stack Deployment](5.4.2-cloudformation-stack/)** — Lint the CloudFormation template with `cfn-lint==1.60.1`, resolve immutable SHA-256 ECR digests, and deploy `brandtracker-staging` (or `prod`) with `WebDesiredCount=0` and `WorkerDesiredCount=0` while RDS initializes.
3. **[5.4.3. SQL Server Migration, Bootstrap Admin & ECS Scale-Up](5.4.3-migration-bootstrap/)** — Execute one-shot VPC Fargate tasks for EF Core migrations (`--migrate`) and initial admin provisioning onto EFS (`--bootstrap-admin`), scale up ECS services, and retrieve the initial admin credentials securely.
4. **[5.4.4. Cloudflare DNS/Proxy, Admin Cloud Hub (`/admin/cloud`) & GitHub OIDC](5.4.4-dns-adminhub-cicd/)** — Point `brandtracker.zill.vn` to the ALB, configure all 15 AWS services inside the **Metronic v9.5.0 Admin Portal (`/admin/cloud`)**, and enable automated OIDC CI/CD rollouts with `scripts/ecs_rollout.py`.
