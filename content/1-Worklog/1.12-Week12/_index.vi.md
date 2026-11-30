---
title: "Worklog Tuần 12"
date: 2026-11-30
publishDate: 2026-11-27
weight: 12
chapter: false
pre: " <b> 1.12. </b> "
---

# Tổng kết và nộp báo cáo thực tập

**Thời gian:** 30/11/2026

**Trạng thái:** Đang thực hiện; chưa hoàn tất việc nộp báo cáo.

### Mục tiêu tuần 12

- Hoàn thiện báo cáo và tổng kết kiến thức, kinh nghiệm tích lũy trong quá trình thực tập.

### Các công việc trong tuần

| Thứ | Công việc | Ngày bắt đầu (phân bổ) | Ngày hoàn thành (phân bổ) | Nguồn tài liệu |
|---|---|---|---|---|
| 2 | Đồng bộ Workshop mới của nhóm, gồm hướng dẫn triển khai, kết quả kiểm thử và 12 ảnh minh chứng mới. | 30/11/2026 | 30/11/2026 (đã hoàn thành) | [Cập nhật Workshop](https://github.com/hoangnhhse183877/fcj-workshop-template/commit/00bce679becc596bc4bc8657b8dbcfb98d959ada) |
| 2 | Rà soát nội dung song ngữ, ngày tháng, thông tin cá nhân, hình ảnh và đường dẫn; sửa cấu hình Hugo và điều hướng ở mức mã nguồn. | 30/11/2026 | 30/11/2026 (đã hoàn thành ở mức mã nguồn) | [Sửa lỗi kỹ thuật](https://github.com/hoangnhhse183877/fcj-workshop-template/commit/3ca4e7a96a75d51713ebc652493c22a22014635a) |
| 2 | Build website Hugo, kiểm tra 74 trang song ngữ, 41 ảnh tham chiếu và 12 tiêu chí giao diện. | 30/11/2026 | 30/11/2026 (đã hoàn thành) | [Kiểm thử CI](https://github.com/hoangnhhse183877/fcj-workshop-template/actions/runs/46412931013) |
| 2 | Merge bản báo cáo đã kiểm thử vào main, triển khai GitHub Pages và bổ sung video Demo chính thức bằng hai ngôn ngữ. | 30/11/2026 | 30/11/2026 (đã hoàn thành) | [Triển khai](https://github.com/hoangnhhse183877/fcj-workshop-template/actions/runs/46423477401); [Cập nhật Demo](https://github.com/hoangnhhse183877/fcj-workshop-template/commit/526cf3b831200e76969427f5a736294b5095f7b7) |
| 2 | Rà soát và đồng bộ Proposal mới, Workshop mục 5.8–5.9 và các tệp sơ đồ kiến trúc của nhóm. | 30/11/2026 | 30/11/2026 (cập nhật mã nguồn) | [Phiên bản nhóm](https://github.com/huyplay/fcaj-workshop/commit/24bf40ab4a893b93b0ff0feac80e25a7ca3a0c14) |
| 2 | Hoàn thiện và nộp báo cáo thực tập theo yêu cầu. | 30/11/2026 | Chưa nộp (hạn dự kiến: 30/11/2026) | — |

### Kiểm tra truy cập đường dẫn (30/11/2026)

Sinh viên xác nhận mở được [website BrandTracker](https://brandtracker.zill.vn/) và cả ba bài đăng Facebook gốc ([Blog 1](https://www.facebook.com/groups/awsstudygroupfcj/posts/2350947399003552/), [Blog 2](https://www.facebook.com/groups/awsstudygroupfcj/posts/2351052395659719/), [Blog 3](https://www.facebook.com/groups/awsstudygroupfcj/posts/2347637312667894)) trên trình duyệt. Sinh viên cũng cung cấp ảnh chụp trình duyệt ngày 30/11 cho thấy [endpoint kiểm tra trạng thái sẵn sàng BrandTracker](https://brandtracker.zill.vn/health/ready) trả về `{"status":"ready"}`. Kết quả xác nhận phản hồi trạng thái sẵn sàng tại thời điểm sinh viên kiểm tra, không phải kiểm thử toàn diện các dịch vụ hay chức năng AI. Sinh viên cung cấp ảnh chụp ngày 30/11 xác nhận [repository mã nguồn BrandTracker](https://github.com/AwsStartup/brand-tracker) tồn tại, ở chế độ Private và truy cập được từ phiên GitHub có quyền của sinh viên. Phản hồi HTTP 404 trước đó phù hợp với việc hạn chế quyền truy cập. Người chấm cần được chủ sở hữu repository cấp quyền để xem mã nguồn riêng tư; chưa xác nhận quyền truy cập công khai. Kết quả này không bảo đảm mọi người chấm đều có quyền truy cập. Sinh viên đã xác nhận đạt 12 tiêu chí kiểm tra giao diện localhost; phiên bản công khai trước lần cập nhật này đã build Hugo, kiểm thử tự động (74 trang, 41 ảnh tham chiếu) và triển khai GitHub Pages thành công. Đã bổ sung [video Demo chính thức](https://www.youtube.com/watch?v=rbqkBkpI2aI). Tài liệu mới của nhóm được đồng bộ trong phiên bản này; việc kiểm tra quyền truy cập công khai lần cuối và nộp báo cáo vẫn chưa hoàn tất.

### Kết quả dự kiến

- Hoàn thiện báo cáo thực tập.
- Tổng hợp kiến thức AWS, NLP, Machine Learning, RAG và Generative AI.
- Đánh giá kiến thức, kỹ năng tích lũy và định hướng phát triển.
- Nộp báo cáo đúng thời hạn.

*Các mốc ngày là phân bổ phục vụ báo cáo; nội dung nghiên cứu không đồng nghĩa với việc đã triển khai hoặc nghiệm thu mô hình production.*
