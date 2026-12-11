> Tài liệu định hướng của giai đoạn đầu. Xem README.md và docs/04_thay_doi_va_kiem_thu.md để biết chức năng, cách chạy và kết quả kiểm tra của bản hiện tại.

# Kiểm thử bản 0.1

Các test tự động trong `support/tests.py` sử dụng SQLite test riêng, không sửa CSDL người dùng.

| Ca | Nội dung |
|---|---|
| T01 | Trang công khai mở được; lịch sử yêu cầu đăng nhập |
| T02 | Đăng ký và chuyển vào dashboard |
| T03 | Tạo sự cố → gợi ý nhóm → thêm nhật ký → cập nhật kết quả |
| T04 | Từ chối dùng thiết bị của tài khoản khác |
| T05 | Tài khoản khác không đọc/sửa phiên hoặc ảnh |
| T06 | Nhận PNG, chuyển JPEG, xem ảnh đúng tài khoản |
| T07 | Từ chối tệp giả ảnh |
| T08 | Chọn dấu hiệu cần kỹ thuật viên thì không hiện các bước tự xử lý |
| T09 | Mô tả không khớp/hòa điểm không ép chọn nhóm |
| T10 | Mô tả không dấu vẫn khớp quy tắc |
| T11 | Chạy seed hai lần không nhân đôi dữ liệu |
| T12 | POST thiếu CSRF bị từ chối |
| T13 | Bài chưa duyệt không xuất hiện trong kho công khai |

Cần kiểm tra thủ công trên máy Windows: cài từ đầu, mở bằng PyCharm, bố cục máy tính/điện thoại, ảnh chụp thực tế và trình duyệt. Chưa đánh giá độ chính xác AI, OCR, tải đồng thời hoặc chất lượng chẩn đoán thực tế. Gợi ý từ khóa có thể sai với câu phủ định, ví dụ “không phải màn hình đen”; đây là giới hạn bản nền tảng.

## Kết quả kiểm tra trong môi trường tạo nguồn — 16/11/2026

- Python 3.12; Django 5.2.19; Pillow 12.3.0.
- `manage.py migrate`: hoàn tất khởi tạo schema.
- `manage.py check`: không phát hiện vấn đề cấu hình.
- `manage.py test`: **13/13 test đạt**.
- Trang HTML được render trong các kiểm thử Django; chưa kiểm tra trực quan trong trình duyệt hoặc chạy trực tiếp trên Windows/PyCharm. Đây là kiểm thử kỹ thuật bản nền tảng, không phải số liệu đánh giá AI.
