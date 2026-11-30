---
title: "Troubleshooting, Lessons & Future Work"
date: 2026-11-30
weight: 9
chapter: false
pre: " <b> 5.9. </b> "
---

### 1. Real-World Troubleshooting Log & Verified Fixes

During containerization, Infrastructure-as-Code authoring, and live AWS deployment (`ap-southeast-1`), our team diagnosed and resolved seven concrete engineering issues:

| # | Observed Failure / Blocker | Root Cause | Implemented Resolution & Verification |
| --- | --- | --- | --- |
| **1** | **`amazon.titan-embed-text-v2:0` invocation failure in Singapore** | Titan Text Embeddings V2 is unavailable in **`ap-southeast-1`** | Configured the live stack to run **`cohere.embed-multilingual-v3`** + **`global.anthropic.claude-sonnet-4-6`** via IAM Task Role and documented the difference clearly alongside the earlier UI test screenshot in Section 5.5 |
| **2** | **Linux ECS containers rejected RDS SQL Server TLS (`Encrypt=True`)** | Default `aspnet:10.0` base images lack the **AWS RDS Global CA** chain | Downloaded and split `https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem` into `/usr/local/share/ca-certificates/` with `update-ca-certificates` inside `Dockerfile.web` and `Dockerfile.worker` |
| **3** | **`aws ecs execute-command` failed when chaining commands with `&&`** | ECS Exec invokes commands directly without a `/bin/sh -c` wrapper | Split reading and deleting `/app/state/dataprotection/admin-bootstrap.txt` into two explicit `execute-command` calls in Section 5.4.3 |
| **4** | **`ecs_rollout.py` failed Task Definition registration with empty `tags`** | AWS `ecs:RegisterTaskDefinition` rejects `"tags": []` when an empty list is passed | Omitted empty `tags` keys, hardened lost-ACK handling, and verified **11/11 tests passing** in `test_ecs_rollout.py` |
| **5** | **`cfn-lint` P0/P1 template violations during pre-deploy checks** | Conditional CloudFront, WAF, EFS, and IAM statements needed strict `ap-southeast-1` compliance | Resolved every rule down to **0 `cfn-lint` errors** across the 1,172-line `cloudformation-commercial.yaml` template |
| **6** | **Post-deploy runtime regressions (Nov 30 · SES v2, Topic Follow, Direct URL)** | Splitting `web` and `worker` containers exposed SES runtime endpoint and Hangfire lock assumptions | Patched `AwsServiceHubEndpoints.cs`, `TopicFollowService.cs`, `AdminBillingService.cs`, and responsive UI layout (`c987853` → `cc361b2`, GitHub Actions Run `#46326676302`, **1,033/1,033 .NET/SQL tests**) |
| **7** | **`~$11/day` billing burn when leaving full staging active 24/7** | 4 always-on ECS Fargate services + RDS `db.t3.small` + NAT Gateway total `$329.95/mo` Gross | Configured **AWS Budgets** (`$200` + SNS alerts), reconciled Cost Explorer (`$4.4013` / Net `$0.00` via `$100` Free Tier Credit), and documented scale-to-zero / clean-up flows in Sections 5.6 and 5.8 |

---

### 2. Engineering Lessons Learned

1. **IaC Static Linting & Migration Gates Prevent Cascading Outages:** Validating `cloudformation-commercial.yaml` with `cfn-lint` and gating service scale-up behind a dedicated `--migrate` one-shot task eliminates crash-loop deployments caused by missing schema tables.
2. **Zero-Static-Key Identity + Shared EFS Keyring Unlock Safe CI/CD:** Using GitHub OIDC + `EcsTaskRole` eliminates embedded keys, while persisting the **ASP.NET Data Protection Keyring** onto **Amazon EFS (`UID/GID 1654`)** prevents invalidated user cookies and CSRF tokens during rolling updates.
3. **FinOps Must Be Architected Early:** Filtering social noise with local **ONNX INT8 (`0 tokens`)** prior to **Amazon Bedrock**, keeping S3 traffic off NAT via an **S3 Gateway VPC Endpoint**, and enforcing **90-day S3 Lifecycle expiration** keep real cloud bills predictable from day one.

---

### 3. Future Development & Scaling Roadmap

- **Phase 1 — Operational Acceptance (`STG-01`, `DR-01`, `AI-01`):** Execute an isolated RDS snapshot/PITR restore drill, run blinded Vietnamese AI quality audits, and validate sustained load before enabling automated paid checkout.
- **Phase 2 — Cost Reduction & Auto Scaling (PostgreSQL + Redis):** Migrate EF Core and Hangfire persistence to **Amazon RDS PostgreSQL Multi-AZ** (**~70% infrastructure cost reduction**), and attach **ECS Application Auto Scaling** backed by **Amazon ElastiCache (Redis)** for multi-replica SignalR SSE and distributed rate limiting.
- **Phase 3 — Agentic AI & Hybrid Vector Evolution:** Adopt **Amazon S3 Vectors Hybrid Search** (Vector + BM25 RRF) and **Amazon Bedrock AgentCore** for multi-step autonomous brand crisis investigation and real-time alerting.
