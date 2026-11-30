---
title: "Bản đề xuất"
date: 2026-11-27
lastmod: 2026-11-30
weight: 2
chapter: false
pre: " <b> 2. </b> "
---

# BrandTracker
## Nền tảng Theo dõi, Phân tích Bằng chứng Mạng xã hội và Quản lý Cải thiện Thương hiệu trên AWS

> **Nguồn và phạm vi đóng góp:** Đây là bản đề xuất chung của nhóm StartUp (FCAJ - FPT - Season 4) cho dự án BrandTracker, được đưa vào báo cáo cá nhân từ [Proposal của nhóm](https://huyplay.github.io/fcaj-workshop/vi/2-proposal/) và [mã nguồn tài liệu](https://github.com/huyplay/fcaj-workshop/tree/main/content/2-Proposal). Kiến trúc, lộ trình, ngân sách và kết quả kỹ thuật dưới đây thuộc phạm vi dự án chung. Vai trò của em là AI; công việc cá nhân được trình bày trong [Worklog](../1-worklog/). Lộ trình nhóm kéo dài đến ngày kết thúc thực tập chính thức (14/12/2026). Báo cáo cá nhân này chỉ ghi nhận công việc đến hạn nộp ngày 30/11/2026; các công việc từ 01/12 đến 14/12 nằm ngoài phạm vi báo cáo hiện tại và sẽ được bổ sung nếu có yêu cầu cập nhật sau. Các mốc tương lai không phải xác nhận công việc cá nhân đã hoàn thành. Dự toán và số liệu Cost Explorer được phân biệt theo tài liệu nhóm; kết quả kiểm thử, triển khai và chi phí quan sát được do nhóm báo cáo, chưa được kiểm chứng độc lập. Bản đồng bộ ngày 30/11/2026 theo [phiên bản nguồn](https://github.com/huyplay/fcaj-workshop/tree/24bf40ab4a893b93b0ff0feac80e25a7ca3a0c14/content/2-Proposal).

### 1. Tóm tắt điều hành

**BrandTracker** là nền tảng hỗ trợ doanh nghiệp B2C tại Việt Nam (bán lẻ, F&B, dịch vụ công nghệ) và các thương hiệu cá nhân theo dõi, phân tích và cải thiện chất lượng sản phẩm/dịch vụ từ các cuộc hội thoại công khai trên **5 mạng xã hội phổ biến**: **Facebook, TikTok, Reddit, Threads và YouTube**. Dự án do nhóm **StartUp** thực hiện trong kỳ thực tập OJT tại **First Cloud AI Journey (FCAJ)** (14/09/2026 – 14/12/2026) gồm 3 thành viên: **Trương Đan Huy** (Leader / Full-stack – Cloud, Backend, DevOps, Data), **Vương Quốc Khánh** (Frontend) và **Nguyễn Hữu Huy Hoàng** (AI).

Thay vì dừng lại ở thống kê cảm xúc bề nổi, hệ thống áp dụng chuỗi xử lý nhiều tầng (**thu thập có kiểm soát → lọc nhiễu & gán nhãn bằng chứng → sàng lọc trên đồ thị 2D/3D → phân tích AI kèm dẫn chứng gốc & phản chứng → chuyển hóa trực tiếp sang CRM theo dõi vấn đề – hành động – kết quả**). Kiến trúc triển khai mục tiêu sử dụng **AWS Cloud (region Singapore `ap-southeast-1`)** theo mô hình container hóa trên **Amazon ECS Fargate**, **Amazon RDS**, **Amazon S3**, **Amazon Bedrock** cùng lớp bảo mật **CloudFront + WAF + IAM + Secrets Manager + CloudFormation**, cho phép khởi chạy giai đoạn pilot tối ưu chi phí và sẵn sàng mở rộng lên mô hình chịu lỗi 2 Availability Zones (Multi-AZ).

### 2. Tuyên bố vấn đề

*Vấn đề hiện tại*

- **Dữ liệu phản hồi phân mảnh & thủ công:** Ý kiến khách hàng về lỗi sản phẩm, dịch vụ hay trải nghiệm thương hiệu nằm rải rác trên Facebook, TikTok, Reddit, Threads và YouTube. Đội ngũ vận hành phải đọc, chụp màn hình và tổng hợp thủ công bằng bảng tính, rất tốn thời gian và dễ bỏ sót tín hiệu quan trọng.
- **Nhiễu ngôn ngữ & mất ngữ cảnh:** Bình luận mạng xã hội tại Việt Nam chứa nhiều spam, quảng cáo, teencode và các câu trả lời ngắn (*"mình cũng bị y hệt"*, *"đã thử nhưng không được"*). Nếu tách rời khỏi bài gốc hoặc bình luận cha, AI rất dễ hiểu sai hoặc đánh rơi ngữ cảnh.
- **Đứt gãy giữa lắng nghe và hành động:** Nhiều công cụ Social Listening truyền thống chi phí cao, chủ yếu trả biểu đồ đếm lượt nhắc chung chung mà khó đối chiếu nguyên văn trích dẫn gốc, đồng thời không gắn liền với quy trình giao việc, xử lý và đo lường kết quả cải thiện nội bộ.
- **Rủi ro ảo giác (hallucination) và bùng nổ chi phí AI:** Đẩy trực tiếp toàn bộ bình luận thô vào mô hình ngôn ngữ lớn gây tốn token, dễ bị thao túng prompt (prompt injection) từ nội dung người dùng và dễ tạo ra kết luận không có căn cứ.

*Giải pháp*

**BrandTracker** giải quyết trọn vẹn bài toán bằng một kiến trúc thống nhất theo nguyên tắc **Evidence-First (lấy bằng chứng làm trung tâm)**:

1. **Thu thập đa nền tảng có kiểm soát:** Tích hợp adapter native cho 5 mạng xã hội kết hợp cổng dự phòng (**Agent Reach v1.6.1** và **Public Crawl** không cần cookie/key), có quản lý hạn mức (`request budget`), `checkpoint/resume`, `SourceGovernor` cooldown trên SQL Server và cơ chế **Fenced Crawl Recovery**.
2. **Định danh thương hiệu & Lọc nhiễu đa tầng:** Quản lý hồ sơ nhận diện thương hiệu (`Brand Identity` gồm tên chuẩn, alias, từ khóa loại trừ tên trùng) cùng chính sách chấm điểm chất lượng bình luận theo phiên bản (`Comment Quality Policy`) để phân tuyến spam, bình luận ngắn cần ngữ cảnh cha và ứng viên có tín hiệu vấn đề.
3. **Sàng lọc bằng chứng trực quan (Evidence Data Lab 2D/3D):** Cho phép người vận hành khám phá cây hội thoại bằng đồ thị **2D / WebGL 3D**, ghim trích dẫn gốc (`EvidenceSpan`), gán nhãn duyệt và khóa snapshot bằng chứng trước khi gửi sang AI.
4. **Phân tích AI có kiểm chứng trên Amazon Bedrock:** Kết hợp tìm kiếm lai (**Lexical Full-Text + Vector**), trích xuất có cấu trúc và bắt buộc đối chiếu trích dẫn gốc bằng mã nguồn (`approved anchor citations`), tách bạch rõ *quan sát (`observation`)*, *phản chứng (`counterEvidence`)*, *giải pháp đề xuất (`hypothesis`)* và *bước kiểm chứng (`validationStep`)*.
5. **Tích hợp Native CRM & Phân quyền Workspace:** Nối trực tiếp 1–20 phản hồi đã duyệt sang **Brand → Case (Vấn đề) → Action (Hành động) → Resolution (Kết quả)** có lưu vết nguồn gốc (`source lineage`), chống ghi trùng (UUID idempotency) và cô lập quyền truy cập theo **Workspace (C01 / C02)**.

*Lợi ích và hoàn vốn đầu tư (ROI)*

- **Tăng tốc độ và độ tin cậy phân tích:** Rút ngắn thời gian tổng hợp hàng trăm bình luận từ nhiều giờ xuống vài phút với đầy đủ đường dẫn gốc, ngữ cảnh cha/con và ý kiến phản biện để ban lãnh đạo ra quyết định chính xác.
- **Tối ưu chi phí vận hành nhờ kiến trúc phân tầng:** Cơ chế lọc nhiều tầng + tái sử dụng kết quả AI (`ResearchReuse`) + phân tầng mô hình Bedrock giúp kiểm soát ngân sách AI ở mức ước tính **~52,20 USD/tháng** cho 100 lượt phân tích/ngày (3.000 lượt/tháng).
- **Khả năng triển khai linh hoạt và thương mại hóa rõ ràng:** Hạ tầng pilot tại `ap-southeast-1` có chi phí cơ sở **276,30 USD/tháng** (~328,50 USD/tháng gồm AI phân tầng) — tiết kiệm đáng kể so với chi phí nhân sự tổng hợp thủ công hoặc thuê công cụ Social Listening enterprise. Nền tảng đã tích hợp sẵn khung quản trị gói dịch vụ trả trước 30 ngày (*Explorer 149.000đ*, *Founder 399.000đ*, *Research Pro 999.000đ*) để kiểm chứng hiệu quả đơn vị kinh tế (unit economics) ở giai đoạn pilot.

### 3. Kiến trúc giải pháp

Hệ thống được thiết kế theo mô hình **Modular Monolith** (ASP.NET Core 10 + EF Core + SQL Server + Hangfire) đóng gói thành cụm container Linux trên **Amazon ECS Fargate** gồm dịch vụ **`web` (`:8080`)**, **`worker` (+ sidecar ONNX `:5192`)** và cặp cổng **`crawl-primary` / `crawl-backup` (`:8091`)** trải đều trong VPC riêng tư, kết nối tới **Amazon RDS for SQL Server** làm nguồn dữ liệu chuẩn (`system of record`), **Amazon S3** (private bucket) cho ảnh/file bài viết và báo cáo xuất, cùng **Amazon Bedrock** cho xử lý AI bảo chứng nguồn gốc.

![Kiến trúc triển khai AWS 2 AZ của BrandTracker](/images/2-Proposal/brandtracker-aws-architecture.png)

![Luồng runtime, phễu lọc Pre-AI 5 tầng và pipeline bằng chứng BrandTracker](/images/2-Proposal/brandtracker-data-evidence-pipeline.png)

*Giải thích luồng runtime & dữ liệu 8 bước trên sơ đồ thứ hai:*

1. **Bước 1 (`BrandTracker Web UI → ECS Web :8080`):** Người dùng tương tác qua HTTP/API có cookie xác thực, CSRF token, kiểm tra quota và phân quyền sở hữu Workspace (`C01/C02`).
2. **Bước 2 (`ECS Web → ECS Worker`):** Yêu cầu thu thập/phân tích được đẩy vào hàng đợi Hangfire SQL để container **ECS Worker** (5 cron jobs định kỳ) xử lý bất đồng bộ.
3. **Bước 3 (`ECS Worker → Crawl Router / Cloud Map → Crawl Gateways`):** `CrawlGatewayRouter` ưu tiên adapter native, tự động failover qua **AWS Cloud Map** tới **Crawl Primary / Backup (`:8091`)** và kết nối mạng xã hội qua NAT Gateway.
4. **Bước 4 (`Layers 1–2 Filter → Layer 3 Semantic Dedupe → Layer 4 ONNX Sidecar :5192`):** Dữ liệu thô đi qua **5 tầng lọc Pre-AI (`0 token` trả phí)** gồm lọc spam/nhiễu và loại trừ tên trùng (Layers 1–2), khử trùng ngữ nghĩa `cosine >= 0.93` (Layer 3), và chấm cảm xúc song ngữ + 11 mẫu vấn đề ABSA trên **ONNX INT8 sidecar `127.0.0.1:5192`** (Layer 4).
5. **Bước 5 (`Layer 4 → Layer 5 Amazon Bedrock`):** Chỉ các cụm phản hồi chất lượng cao mới được gửi lên **Amazon Bedrock** (**Converse API `Claude Sonnet 4.6` + Bedrock Guardrails + `Cohere Embed Multilingual v3`** tại `ap-southeast-1`) để trích xuất và tổng hợp.
6. **Bước 6 (`Bedrock ↔ Evidence Lab 2D/3D`):** Người duyệt kiểm tra trích dẫn trên đồ thị **Evidence Lab (2D/3D)**, ghim `EvidenceSpan` và code backend đối chiếu ngược về đúng `ContentVersion` gốc.
7. **Bước 7 (`Evidence Lab → Native Kanban CRM`):** Đẩy **1-Click** sang **Native Kanban CRM** (*Case → Action → Resolution*).
8. **Bước 8 (`Persistence & Media`):** Mọi nội dung chuẩn, chỉ số AI và bảng CRM ghi bền vào **RDS SQL Server** (`Canonical Content`, `Derived Store`, `CRM Tables`), còn ảnh/snapshot lưu trên **Amazon S3** riêng tư.

*Dịch vụ AWS sử dụng*

- **Amazon Route 53 / Cloudflare DNS & AWS Certificate Manager (ACM):** Định tuyến tên miền (`brandtracker.zill.vn`) và quản lý chứng chỉ TLS/HTTPS (CloudFront dùng chứng chỉ `us-east-1`, ALB dùng chứng chỉ regional `ap-southeast-1`).
- **Amazon CloudFront & AWS WAFv2:** Phân phối nội dung tĩnh tốc độ cao, bảo vệ lớp biên khỏi tấn công web phổ biến, đồng thời chuyển tiếp an toàn API/session cookie/CSRF (không cache `/api` và `/admin`).
- **Application Load Balancer (ALB):** Tiếp nhận lưu lượng HTTPS ở Public Subnets (2 AZ), kiểm tra sức khỏe `/health/ready` và điều phối tới ECS Fargate tasks qua target type IP.
- **Amazon VPC, NAT Gateway & VPC Endpoints:** Cách ly hoàn toàn ứng dụng và database trong Private/DB Subnets trải 2 AZ, dùng **S3 Gateway Endpoint** và **Bedrock Runtime Interface Endpoint (PrivateLink)** giữ lưu lượng AWS nội bộ, còn NAT Gateway phục vụ kết nối outbound tới các nền tảng mạng xã hội.
- **Amazon ECS (Fargate), Amazon ECR & AWS Cloud Map:** Lưu trữ 4 OCI images (`web`, `worker`, `sentiment`, `crawl-gateway`) theo SHA-256 digest bất biến trên ECR, chạy các dịch vụ Web, Worker (+ sidecar ONNX `:5192`) và cặp Crawl Gateway (Primary/Backup `:8091`) không cần quản trị EC2, đồng thời phân giải DNS nội bộ `brandtracker.internal` qua AWS Cloud Map.
- **Amazon RDS for SQL Server (Multi-AZ) & Amazon EFS:** RDS lưu trữ tập trung hội thoại chuẩn hóa, quyền workspace, CRM, retrieval trace và Hangfire queue với automated backups/PITR. Regional EFS Access Point (UID/GID 1654) chia sẻ Data Protection keyring đồng bộ giữa các API/Worker replica.
- **Amazon S3:** Lưu trữ riêng tư (Block Public Access) cho ảnh/tệp đính kèm bài viết, payload nén, snapshot báo cáo và log kiểm toán.
- **Amazon Bedrock:** Cung cấp tầng suy luận LLM (**Converse API** với `Claude Sonnet 4.6` / `Haiku 4.5`, **Bedrock Guardrails** và **Cohere Embed Multilingual v3** tại `ap-southeast-1`, thay thế `Titan v2` vốn chưa mở ở Singapore) với phân tầng model để trích xuất vấn đề, kiểm tra trích dẫn và tổng hợp khuyến nghị.
- **AWS IAM, Secrets Manager, KMS & CloudTrail:** Tách bạch execution role, task role (dùng ECS Container Credentials tạm thời), migration principal và GitHub Actions OIDC deploy role, mã hóa 4 secret tập trung qua KMS CMK, đồng thời ghi vết kiểm toán toàn bộ control plane.
- **Amazon CloudWatch, Amazon SNS, AWS Budgets & CloudFormation:** Thu gom log/metrics/alarm, gửi cảnh báo vận hành qua SNS, theo dõi ngân sách qua Budgets và quản trị toàn bộ hạ tầng bằng Infrastructure as Code (`infra/aws/cloudformation-commercial.yaml`).

*Thiết kế thành phần*

- **Giao diện Web & Quản trị (Presentation Layer):** Ứng dụng 5 phân hệ hợp nhất (*Thương hiệu → Theo dõi & thu thập → Phản hồi → Phân tích → Vấn đề & hành động*), **Evidence Data Lab 2D/WebGL 3D**, **Native Kanban CRM** và **Admin Service Hub** (React 19 + Twenty UI 2.56.0 + màn hình giám sát 15 dịch vụ AWS).
- **Tầng Điều phối & Bảo mật API (`ECS Web :8080` / `TopProblem.Api`):** Xác thực session/cookie, bảo vệ CSRF, kiểm soát hạn mức quota, idempotency key và phân quyền **Workspace C01/C02**.
- **Tầng Thu thập & Dự phòng (`ECS Worker` + `CrawlGatewayRouter` + `Crawl Primary/Backup :8091`):** Hàng đợi nền Hangfire SQL (5 cron schedules) kết hợp adapter native và cặp cổng HTTP dự phòng phân giải qua **AWS Cloud Map**, bảo vệ bằng `CrawlExecutionLease`, `SourceGovernor` cooldown và `Fenced Crawl Recovery`.
- **Tầng Lọc Pre-AI 5 Lớp & Sidecar ONNX (`Layers 1–4`):** Chạy tuần tự **SignalFilter & Brand Exclusions (L1–L2)** → **Semantic Deduplication `cosine >= 0.93` (L3)** → **Local ONNX INT8 Sentiment Sidecar `127.0.0.1:5192`** chấm cảm xúc 2 cực và **11 mẫu vấn đề ABSA** (L4) giúp cắt nhiễu ở mức `0 token` trả phí.
- **Tầng Phân tích AI có Bằng chứng (`Layer 5 · Amazon Bedrock`):** Gọi **Bedrock Converse API + Guardrails + Cohere Embed v3**, trích xuất theo JSON schema, đối chiếu ngược từng `EvidenceSpan` về `ContentVersion` trong SQL Server và ghi `Provider Call Journal`.
- **Tầng Lưu trữ & CRM Native (`RDS SQL Server` + `Amazon S3` + `CrmService`):** SQL Server lưu 3 nhóm dữ liệu chuẩn (`Canonical Content`, `Derived Store`, `CRM Tables`), còn S3 quản lý media/snapshots. Luồng CRM kiểm soát vòng đời *Case → Action → Resolution* và tự ẩn trích dẫn nếu nguồn gốc bị sửa/xóa/thu hồi quyền.

### 4. Triển khai kỹ thuật

*Các giai đoạn triển khai*

Dự án được triển khai bài bản qua 4 giai đoạn xuyên suốt kỳ OJT 12 tuần:

1. **Giai đoạn 1 — Nghiên cứu học thuật, chốt kiến trúc & dựng MVP (Tuần 1–4):** Học nền tảng AWS (IAM, VPC, EC2, S3, RDS, Docker/ECS), tham chiếu GummySearch & 5 bài báo nghiên cứu (CHI 2026, ACL Findings 2026, ACM TOIS 2026...), chốt **10 ADR** và dựng hoàn chỉnh MVP crawler 5 mạng xã hội, xử lý tiếng Việt/teencode, chỉ mục ngữ nghĩa (307/307 nội dung) kèm bộ đo Recall/nDCG.
2. **Giai đoạn 2 — Mở rộng tính năng doanh nghiệp, CRM Native & Data Lab 3D (Tuần 5–8):** Xây dựng Topic Follow, AI Reuse, bộ đánh giá chất lượng tiếng Việt (62 Python tests), tái cấu trúc thương hiệu **BrandTracker**, triển khai **CRM Native**, **Brand Identity + Collection Snapshot**, phân quyền **Workspace C01/C02a/C02b**, **Evidence Data Lab 2D/WebGL 3D** và **Source Governor** (đạt 792 .NET/SQL tests).
3. **Giai đoạn 3 — Hoàn thiện vận hành, kiến trúc AWS 2 AZ & luồng CRM Intake (Tuần 9–10):** Di chuyển Admin sang React 19 + Twenty UI 2.56, triển khai **Fenced Crawl Recovery**, **Comment Quality Scoring**, tích hợp **Agent Reach v1.6.1** & **Public Crawl**, khép kín luồng **Reviewed Feedback → CRM Intake** (961 tests), thiết kế bộ sơ đồ AWS 2 AZ, kiến trúc SQL/S3 và dự toán chi phí AWS + Amazon Bedrock.
4. **Giai đoạn 4 — Thương mại hóa, AWS IaC/CI-CD, ONNX Sidecar & Deploy Staging (Tuần 11–12):** Hoàn thiện gói nâng cấp thương mại (`feat/commercial-v1`), bổ sung **Local ONNX INT8 Sentiment Sidecar (`127.0.0.1:5192`) + 11 mẫu vấn đề ABSA**, **AWS CloudFormation** (đạt 0 lỗi `cfn-lint` cho `ap-southeast-1`), script rollout/rollback ECS Fargate (`scripts/ecs_rollout.py`) đẩy 4 ECR images, triển khai live thành công stack `brandtracker-staging` (4/4 ECS services + RDS `db.t3.small` + EFS + ACM `ISSUED` + Bedrock `Claude Sonnet 4.6` / `Cohere Embed v3`), nâng kiểm thử lên **1.033/1.033 .NET/SQL tests (0 skip)** + **11/11 ECS rollout tests** (`30/11`) và hoàn thiện tài liệu Workshop triển khai.

*Yêu cầu kỹ thuật*

- **Backend & Database:** .NET SDK 10, ASP.NET Core Minimal API, Entity Framework Core (43 migrations, 75 bảng), SQL Server 2019/2022 (hoặc RDS SQL Server + chứng chỉ `global-bundle.pem`), Hangfire SQL storage.
- **Frontend & UI Testing:** HTML/CSS/Vanilla JS, D3/ECharts/WebGL 3D (Evidence Lab), React 19 + TypeScript + `twenty-ui` 2.56 + esbuild (Admin Dashboard & 15-service AWS Service Hub), Playwright Chromium.
- **AI, Search & Crawler:** Phễu Pre-AI 5 tầng (`SignalFilter`, `Identity Exclusions`, `Cosine >= 0.93 Dedupe`, **Local ONNX INT8 Sidecar `:5192`**, **Amazon Bedrock Converse + Guardrails + Cohere Embed v3**), bộ đánh giá Python (62 tests), adapter đa nền tảng & cụm Crawl Gateway (`crawl-primary` / `crawl-backup` `:8091`).
- **Cloud & DevOps:** 4 Dockerfile multi-stage (`web`, `worker`, `sentiment`, `crawl-gateway`), AWS CloudFormation (`cfn-lint`), GitHub Actions + OIDC, script triển khai ECS Fargate pin digest bất biến & chạy migration `--migrate` tách biệt, AWS SDK Container Credentials.

### 5. Lộ trình & Mốc triển khai

- **Tháng 1 (Tuần 1–4 · 14/09 – 09/10/2026):**
  - Học nền tảng AWS, thành lập nhóm **StartUp** (3 thành viên), tham dự 3 sự kiện AWS/FCAJ (Buildrathon Kickoff 26/09, AWS Cloud & AI Day 29/09, Fireside Chat Dr. Werner Vogels 02/10).
  - Rà soát nghiên cứu, chốt 10 ADR, khởi tạo repo (`03/10`) và hoàn thành MVP thu thập 5 mạng xã hội + tìm kiếm ngữ nghĩa + CI cơ bản.
- **Tháng 2 (Tuần 5–8 · 12/10 – 08/11/2026):**
  - Hoàn thiện Topic Follow, bộ Evaluation tiếng Việt, tham dự Meetup FCAJ Bitexco (24/10).
  - Tái cấu trúc **BrandTracker**, bàn giao CRM Native, Brand Identity, Workspace Isolation (C01/C02), Evidence Data Lab 2D/3D và Source Governor (792 .NET/SQL tests pass).
- **Tháng 3 (Tuần 9–12 · 09/11 – 30/11/2026, mốc chốt báo cáo hiện tại):**
  - Hoàn thành Admin Twenty UI (React 19), Crawl Recovery, tham dự Workshop Strands Agents & Bedrock AgentCore (14/11).
  - Tích hợp Agent Reach/Public Crawl, khép kín luồng Reviewed Feedback → CRM (961 tests), hoàn thiện sơ đồ AWS 2 AZ + dự toán Bedrock/S3, sửa dứt điểm lỗi P0/P1 CloudFormation (`cfn-lint` 0 lỗi), tách `ECS Web`/`ECS Worker` + sidecar ONNX INT8 (`:5192`), triển khai staging thực tế `brandtracker-staging` (`4/4` ECS services, ACM `ISSUED`, Bedrock `Claude Sonnet 4.6` + `Cohere Embed v3`), đạt **974/974 tests** (Release Audit 27/11) → **1.033/1.033 tests** (`30/11` Run `#46326676302`) và hoàn thiện tài liệu Workshop/báo cáo cuối kỳ OJT (chưa xác nhận nộp báo cáo cá nhân).
- **Sau kỳ thực tập (Giai đoạn mở rộng dự kiến):**
  - Nghiệm thu vận hành tải thực tế AWS staging (`STG-01`), diễn tập phục hồi thảm họa (`DR-01`), đánh giá mù chất lượng AI trên bộ nhãn chuẩn tiếng Việt (`AI-01`), mở rộng sang **RDS PostgreSQL Multi-AZ** để tối ưu ~70% chi phí hạ tầng và tích hợp **Amazon Bedrock AgentCore** cho tác vụ điều tra thương hiệu tự động.

### 6. Ước tính ngân sách

Dự toán được lập từ đơn giá chính thức **AWS Price List tại region Singapore (`ap-southeast-1`)** cho **720 giờ/tháng**, giả định mức tải pilot **100 lượt tìm kiếm + 100 lượt phân tích AI/ngày** (On-Demand, chưa trừ Free Tier/credits, nguồn đối chiếu chi tiết tại `docs/operations/aws-pilot-cost-2026-11-17.json`).

*So sánh chi phí hạ tầng AWS theo 3 kịch bản (USD/tháng, chưa tính AI)*

| Hạng mục (`ap-southeast-1`, 720h/tháng) | Kịch bản 1: Pilot Express (Single-AZ) | Kịch bản 2: Production HA (SQL Std Multi-AZ) | Kịch bản 3: Tối ưu dài hạn (PostgreSQL Multi-AZ)* |
| --- | ---: | ---: | ---: |
| **ECS Fargate API** (1 vCPU / 4 GiB · 1 / 2 / 2 tasks) | 52,33 | 104,66 | 104,66 |
| **ECS Fargate Crawl Gateway** (0,25 vCPU / 0,5 GiB · 1 / 2 / 2 tasks) | 11,09 | 22,18 | 22,18 |
| **Amazon RDS DB Instance** (`db.t3.medium` Express / `db.m6i.large` Multi-AZ / `db.t4g.medium` PG Multi-AZ) | 74,88 | 1.530,72 | 146,16 |
| **RDS Storage** (50 GiB gp3) | 6,90 | 13,80 | 15,00 |
| **ALB + LCU allowance + Public IPv4** | 31,10 | 31,10 | 31,10 |
| **NAT Gateway + EIP + Data allowance** (1 / 2 / 2 AZ) | 50,00 | 100,00 | 100,00 |
| **VPC Interface Endpoints** (0 / 10 / 10 endpoint-AZ) | 0,00 | 93,60 | 93,60 |
| **Dịch vụ phụ & lưu lượng thấp** (CloudFront, WAF, Route 53, ECR, S3, EFS, CloudWatch, Secrets/KMS, Backup) | 50,00 | 65,00 | 65,00 |
| **Tổng hạ tầng / tháng** | **276,30 USD** | **1.961,06 USD** | **577,70 USD** |
| **Bình quân hạ tầng / ngày** | **9,21 USD** | **65,37 USD** | **19,26 USD** |

*\*Kịch bản 3 là phương án tối ưu dài hạn sau khi migrate EF Core/Hangfire từ SQL Server sang PostgreSQL, giúp giảm ~70% chi phí hạ tầng so với SQL Server Standard Multi-AZ mà vẫn giữ nguyên kiến trúc HA 2 AZ.*

*Ước tính chi phí AI qua Amazon Bedrock (giả định 100 workflow/ngày × 30 ngày = 90M input + 18M output tokens/tháng)*

| Chiến lược phân tầng Model (Standard Global Cross-Region) | Input / 1M tokens | Output / 1M tokens | Chi phí AI ước tính / tháng |
| --- | ---: | ---: | ---: |
| Claude Haiku 5.5 (100% workload) | 0,10 USD | 0,50 USD | 18,00 USD |
| **Phân tầng khuyến nghị: 90% Haiku 5.5 + 10% Sonnet 5.5** | — | — | **52,20 USD** |
| Claude Sonnet 5.5 (100% workload) | 2,00 USD | 10,00 USD | 360,00 USD |

*\*\*Lưu ý đối chiếu 2 bảng trên với stack staging thực tế (`29–30/11`):*
- *Bảng hạ tầng trên tính từ đơn giá tham chiếu ngày `17/11/2026` (gộp 1 API `1 vCPU / 4 GiB` + 1 Gateway `0,25 vCPU / 0,5 GiB`, RDS `db.t3.medium 50 GiB`, mô hình AI tham chiếu `Haiku 5.5 / Sonnet 5.5`). Trên stack **`brandtracker-staging`** triển khai thực tế tại `ap-southeast-1` theo `infra/aws/cloudformation-commercial.yaml`: RDS hạ xuống **`db.t3.small 30 GiB`** (`48,78 USD/tháng`) để tiết kiệm, AI thực chạy dùng **`global.anthropic.claude-sonnet-4-6`** + **`cohere.embed-multilingual-v3`**, còn 4 ECS Fargate services tách riêng (`web 0,5/1G`, `worker+sentiment 2/4G`, `crawl-primary 1/2G`, `crawl-backup 1/2G` = `199,65 USD/tháng`) + 1 NAT + ALB + WAFv2 tiêu thụ **`~330 USD/tháng`** nếu bật liên tục 24/7 (`4,40 USD` cho ~10–11h đo thực tế ngày 29/11, Net `0 USD` sau Free Tier Credit). Nếu chỉ bật test ngắn ngày (~3–7 ngày/tháng) hoặc tối giản không NAT/backup crawl, chi phí thực tế chỉ khoảng **`30 – 85 USD/tháng`**.*

*Tổng ngân sách dự kiến cho giai đoạn Pilot*

- **Gói Pilot khởi điểm (Hạ tầng Pilot Express + AI phân tầng Bedrock):** chi phí cơ sở mô hình hóa **~328,50 USD/tháng** (**~3.942 USD/12 tháng**), biên dự toán linh hoạt **310 – 450 USD/tháng** (tương đương **3.720 – 5.400 USD/12 tháng**).
- **Lưu ý minh bạch:** Dự toán chưa bao gồm thuế VAT, phí mua tên miền, gói AWS Support trả phí và chi phí API mạng xã hội trả phí (nếu nâng cấp ngoài nguồn công khai).

### 7. Đánh giá rủi ro

*Ma trận rủi ro*

| Rủi ro | Mức ảnh hưởng | Xác suất |
| --- | --- | --- |
| Nền tảng mạng xã hội chặn truy cập (CAPTCHA, 429, yêu cầu đăng nhập) làm giảm độ phủ thu thập | Cao | Cao |
| Chi phí token AI hoặc hạ tầng Cloud tăng đột biến, chạm trần 10 GB của SQL Server Express | Cao | Trung bình |
| AI suy diễn sai (hallucination) hoặc bị prompt injection từ bình luận mạng xã hội | Cao | Trung bình |
| Lỗi triển khai/migration database hoặc rò rỉ quyền dữ liệu giữa các workspace/tài khoản | Cao | Thấp |

*Chiến lược giảm thiểu*

- **Nguồn dữ liệu xã hội:** Áp dụng `SourceGovernor` (cooldown bền vững trên SQL), giới hạn request budget, cơ chế `checkpoint/resume`, chuỗi gateway dự phòng (**Agent Reach** + **Public Crawl**) và báo cáo trung thực trạng thái `Partial` thay vì che giấu thiếu dữ liệu.
- **Chi phí Cloud & AI:** Bật `AI Result Reuse` tránh gọi lại model khi dữ liệu không đổi, áp dụng phân tầng model Haiku/Sonnet, ghi nhật ký `Provider Call Journal`, đặt cảnh báo **AWS Budgets** & CloudWatch Alarms và lập lộ trình chuyển sang RDS PostgreSQL khi dữ liệu tăng trưởng.
- **Chất lượng & Bảo mật AI:** Bắt buộc đối chiếu `EvidenceSpan` nguyên văn bằng mã nguồn, giữ bước người duyệt khóa snapshot bằng chứng trên **Evidence Data Lab**, cô lập nội dung mạng xã hội như dữ liệu không tin cậy để chặn prompt injection.
- **Hạ tầng & Phân quyền:** Kiểm tra tự động **1.033 .NET/SQL tests** & `cfn-lint` 0 lỗi, cô lập chặt quyền theo **Workspace C01/C02**, dùng **ECS Task Role Container Credentials** tạm thời (không hardcode AWS key) và bắt buộc HTTPS + CSRF + mã hóa secret qua **AWS Secrets Manager**.

*Kế hoạch dự phòng*

- **Khi nguồn thu thập tự động bị chặn:** Hệ thống tự động dừng an toàn ở trạng thái `Partial`, bảo toàn dữ liệu đã thu được và cho phép người vận hành nhập thủ công danh sách URL (TXT/Excel) hoặc chạy lại sau khi hết thời gian cooldown.
- **Khi triển khai hoặc migration gặp sự cố:** Script `scripts/ecs_rollout.py` chạy tác vụ `--migrate` độc lập trước khi cập nhật service. Nếu lỗi sẽ tự động rollback về task definition revision ổn định trước đó.
- **Khi sự cố dữ liệu nghiêm trọng:** Cô lập traffic ghi, khôi phục RDS từ automated snapshot/PITR kết hợp khôi phục EFS keyring vào database độc lập, đối soát quyền và tính toàn vẹn trước khi chuyển đổi (cutover). Trong giai đoạn pilot, AI và cổng thanh toán mặc định ở trạng thái đóng cho tới khi vượt qua các cổng nghiệm thu staging (`STG-01`, `DR-01`, `AI-01`).

### 8. Kết quả kỳ vọng

*Cải tiến kỹ thuật*

- Xây dựng thành công nền tảng **BrandTracker** hoàn chỉnh từ đầu đến cuối cho 5 mạng xã hội (Facebook, TikTok, Reddit, Threads, YouTube), khép kín vòng nghiệp vụ **Thu thập → Lọc & Gán nhãn → Sàng lọc đồ thị 2D/3D → AI phân tích kèm bằng chứng gốc → Native CRM quản lý vấn đề, hành động và kết quả**.
- Thiết lập kỷ luật kỹ thuật cao với **1.033/1.033 .NET/SQL Integration tests đạt (0 skip)** (tăng từ 974/974 ở Audit 27/11), **UI Surfaces / Motion / Astryx QC đạt**, **62 Python evaluation + 15 Bridge tests**, **11/11 bài test ECS rollout/rollback**, **0 lỗ hổng NuGet/npm** và bộ mã hạ tầng **AWS CloudFormation** sạch lỗi (**0 lỗi `cfn-lint`** cho `ap-southeast-1`).

*Giá trị dài hạn*

- Hình thành kho dữ liệu phản hồi khách hàng chuẩn hóa, có truy vết nguồn gốc phục vụ cải tiến sản phẩm/dịch vụ liên tục cho doanh nghiệp B2C Việt Nam và làm tập dữ liệu nền cho nghiên cứu đánh giá NLP/AI tiếng Việt.
- Tạo nền tảng kiến trúc AWS hiện đại, dễ mở rộng và tái sử dụng: sẵn sàng nghiệm thu staging, mở rộng sang **Amazon S3 artifact store**, **RDS PostgreSQL Multi-AZ**, **Amazon Bedrock Converse** và tích hợp sâu hơn với **Strands Agents SDK / Bedrock AgentCore** trong lộ trình phát triển tiếp theo của nhóm **StartUp**.
