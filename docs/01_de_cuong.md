> Tài liệu định hướng của giai đoạn đầu. Xem README.md và docs/04_thay_doi_va_kiem_thu.md để biết chức năng, cách chạy và kết quả kiểm tra của bản hiện tại.

# Đề cương khởi đầu — DoAn2

## Thông tin

- Sinh viên: Nguyễn Anh Huy — MSSV: 237529 — Lớp: DH23TIN09.
- Tên dự kiến: **Xây dựng hệ thống hỗ trợ chẩn đoán và hướng dẫn khắc phục lỗi máy tính, laptop dựa trên mô tả và hình ảnh bằng trí tuệ nhân tạo.**
- Triển khai: web Python/Django, chạy local trong giai đoạn đầu.

## Vấn đề và mục tiêu

Người dùng thường mô tả lỗi thiếu thông tin, khó chọn đúng hướng dẫn và không lưu được các bước đã thử. Hệ thống hỗ trợ ghi nhận triệu chứng, dùng AI phân loại nhóm lỗi, khai thác nội dung ảnh thông báo lỗi và tra cứu tài liệu để đề xuất hướng kiểm tra. Không xác định chắc chắn hỏng linh kiện chỉ từ một ảnh hoặc một câu mô tả.

Mục tiêu bản nộp: hoàn thành luồng tiếp nhận → hỏi thêm → tra cứu → hướng dẫn có nguồn → ghi nhận kết quả → đề xuất hỗ trợ chuyên môn. Đánh giá phần AI trên tập kiểm thử tách biệt.

## Phạm vi

Máy tính Windows; 8 nhóm lỗi: nguồn, hiển thị, màn hình dừng/mã lỗi, khởi động, mạng, âm thanh, hiệu năng/nhiệt độ, cập nhật. Phải có quy tắc phân biệt các nhóm giao nhau. AI tự huấn luyện tập trung phân loại văn bản; OCR dùng mô hình sẵn; ảnh ngoại hình là bằng chứng bổ sung. Cửa hàng và tài trợ là phần mở rộng sau luồng chính.

## Chức năng

| Mã | Chức năng | Bản 0.1 |
|---|---|---|
| F01 | Tài khoản, đăng nhập, đăng xuất | Có |
| F02 | Thêm và xem thiết bị | Có |
| F03 | Nhập sự cố, tải một ảnh | Có |
| F04 | Phân loại nhóm lỗi bằng AI | Mới có quy tắc từ khóa |
| F05 | Đọc thông báo trong ảnh, người dùng xác nhận | Chưa có |
| F06 | Hỏi đáp làm rõ theo ngữ cảnh | Mới hiển thị câu hỏi tĩnh |
| F07 | Hướng dẫn và nguồn | 3 bài mẫu |
| F08 | Nhật ký, cập nhật kết quả, lịch sử | Có |
| F09 | Quản trị kiến thức, nhóm lỗi | Có qua Django admin |
| F10 | Tra cứu cửa hàng và chuyển hỗ trợ | Chưa có |
| F11 | Thống kê đánh giá AI | Chưa có |

## Dữ liệu bản đầu

| Bảng | Mục đích | Quan hệ chính |
|---|---|---|
| auth_user | Tài khoản Django | Một tài khoản có nhiều thiết bị/phiên |
| support_device | Thiết bị | Thuộc một tài khoản |
| support_category | Nhóm lỗi và từ khóa | Có nhiều bài kiến thức |
| support_article | Điều kiện, câu hỏi, bước kiểm tra, URL nguồn | Thuộc một nhóm lỗi |
| support_incident | Triệu chứng, ảnh, nhóm gợi ý, trạng thái | Thuộc tài khoản và thiết bị |
| support_progressnote | Bước đã thử, thông tin bổ sung, kết quả | Thuộc một phiên |

Ngoài ra Django có các bảng session, quyền, nhóm, nhật ký quản trị và migrations. Bản đầu lưu một ảnh trong Incident; giai đoạn nhiều ảnh nên tách IncidentImage. Khi tích hợp AI nên có Prediction, ModelVersion và thông tin lần dự đoán để tái hiện kết quả.

## Kiến trúc

Giao diện Django templates → views/forms → service phân loại/tra cứu → ORM → SQLite. Media lưu riêng và truy cập qua view kiểm tra chủ sở hữu. Huấn luyện trên Kaggle là quy trình riêng; backend chỉ tải mô hình để suy luận. Không dùng notebook làm máy chủ web.

## Tiến độ theo kết quả

| Mốc | Công việc | Điều kiện hoàn thành |
|---|---|---|
| A | Cài và chạy bản 0.1 | Tạo thiết bị, sự cố, tải ảnh và xem lịch sử được |
| B | Chốt thiết kế | Giảng viên thống nhất phạm vi; hoàn thành use case và ERD |
| C | Thu thập dữ liệu | Có hướng dẫn gán nhãn và bộ tình huống có nguồn |
| D | Train baseline | Có notebook, mô hình, Macro-F1 và ma trận nhầm lẫn thật |
| E | Tích hợp AI + OCR | Dùng mô hình đúng phiên bản, xác nhận chữ đọc từ ảnh |
| F | Hoàn thiện | Kiểm thử, chụp giao diện, viết báo cáo và demo |

Trong tuần đầu: ngày 1 chạy nguồn; ngày 2 học models và luồng views; ngày 3 chốt UML; ngày 4–5 biên soạn thêm bài kiến thức và quy tắc nhãn; ngày 6–7 kiểm tra dữ liệu, viết phần giới thiệu/phân tích thiết kế. Thời gian thực tế điều chỉnh theo hạn nộp.

## Bố cục báo cáo

1. Tổng quan: lý do, mục tiêu, phạm vi, nghiên cứu liên quan.
2. Cơ sở lý thuyết: phân loại văn bản, OCR, truy xuất tài liệu, kiến trúc web.
3. Phân tích và thiết kế: yêu cầu, use case, activity/sequence, CSDL, giao diện.
4. Xây dựng: dữ liệu, huấn luyện, tích hợp, xử lý tệp và phân quyền.
5. Kiểm thử và đánh giá: kết quả chức năng và AI đo thực tế, ví dụ sai, giới hạn.
6. Kết luận và hướng phát triển.

Không điền độ chính xác AI hoặc thời gian xử lý khi chưa đo. Các số liệu minh họa phải được đánh dấu là minh họa.
