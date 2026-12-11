# Giao diện và rà soát nghiệp vụ – 19/11/2026

## Những thay đổi chính

| Phần | Sau khi chỉnh |
|---|---|
| Điều hướng | Menu bên có mục đang chọn; thanh chức năng phía trên; đường dẫn quay lại và tab theo phiên |
| Trang tổng quan | Làm rõ quy trình hỗ trợ và giới hạn chức năng; số bài/nhóm đọc từ dữ liệu thực |
| Phiên hỗ trợ | Tìm từ khóa, lọc trạng thái, phân trang giữ bộ lọc, trạng thái phân biệt bằng chữ và màu |
| Thiết bị | Thêm, sửa và tạo phiên với thiết bị chọn sẵn; tiếp tục tạo phiên sau khi thêm máy |
| Biểu mẫu | Nhãn rõ, dấu bắt buộc, lỗi liên kết về trường, thông báo lưu thành công; xem trước và bỏ ảnh đã chọn |
| Chi tiết sự cố | Đưa hai cách hỗ trợ lên trước; nhật ký theo thời gian; ảnh/tài liệu mở khi cần |
| Hội thoại | Điền sẵn mô tả ở lượt đầu; tự đến lượt mới sau khi gửi; nút điền nhanh Có/Không/Không rõ khi tình huống hỗ trợ |
| Hướng dẫn | Đưa bước hiện tại và kết quả lựa chọn lên trước; xem lịch sử; xác nhận trước khi làm lại nhánh |
| Kho kiến thức | Tìm không dấu/có dấu trong tiêu đề, phạm vi và nhóm; lọc nhóm; bài gọn, mở chi tiết khi cần |

Giao diện dùng tài nguyên đi kèm, không cần CDN hoặc font ngoài. CSS có điểm chuyển bố cục cho màn hình nhỏ, menu thu gọn, focus bàn phím và chế độ giảm chuyển động. Tham khảo nguyên tắc nhãn, hướng dẫn và thông báo lỗi của W3C WAI: https://www.w3.org/WAI/tutorials/forms/ . Chưa tuyên bố đạt toàn bộ WCAG.

## Lỗi và điểm thiếu hợp lý đã xử lý

1. **Thiếu thư viện khi cài mới:** requirements.txt trước đây chỉ có Django và Pillow dù tra cứu cần sklearn và bộ phân loại cần numpy/scipy/joblib. Đã hợp nhất phiên bản khớp manifest mô hình phát triển.
2. **Hướng dẫn chạy không còn đúng bản tích hợp:** README cũ nói chưa có chatbot/mô hình và yêu cầu Python 3.12 trong khi máy người dùng đang có 3.13. Đã viết lại, phân biệt cài mới với cập nhật, phân loại với hội thoại và chế độ local với khả năng kết nối thực.
3. **Phiên nguy hiểm đổi được thành Đã khắc phục/Đang tìm hiểu:** giới hạn lựa chọn trên giao diện và kiểm tra dữ liệu POST phía máy chủ. Phiên vẫn cần kỹ thuật viên; sau khi được kiểm tra an toàn, người dùng tạo phiên mới để theo dõi tiếp.
4. **Tạo phiên khi chưa có máy dẫn tới biểu mẫu không hoàn tất được:** đổi thành bước thêm thiết bị và tự chuyển tiếp sau khi lưu; chỉ nhận thiết bị thuộc tài khoản.
5. **Đăng nhập mất trang đang muốn mở:** biểu mẫu giữ tham số next; Django tiếp tục kiểm tra đích chuyển hướng.
6. **Nguồn AI bị mất khi điều phối lại bước:** nếu giữ phần diễn giải do mô hình tạo, giữ cả nguồn đã dùng của phần đó và nguồn kịch bản. Nếu thay diễn giải bằng nội dung điều phối, dùng nguồn kịch bản tương ứng.
7. **Có thể trả hướng dẫn từ một yêu cầu AI cũ khi phiên vừa bị đánh dấu nguy hiểm:** đọc lại cờ nguy hiểm trước khi lưu kết quả, ưu tiên trạng thái dừng; giao diện vẫn che hướng dẫn cũ khi phiên có cờ này.
8. **Ảnh điện thoại có thể hiển thị sai chiều:** áp dụng hướng EXIF trước khi chuyển JPEG và xóa metadata.
9. **POST rỗng không hiện lỗi ở trang thiết bị, POST thao tác không tồn tại bị bỏ qua:** bind biểu mẫu đúng theo phương thức; trả lỗi thao tác không hợp lệ.
10. **Tìm bài quá hạn chế và kết quả quá dài:** mở rộng tìm không dấu, lọc nhóm, phân trang; không hiển thị bài chưa xuất bản hoặc nguồn không phải HTTPS trong kho giao diện.
11. **Lịch sử dài khó thấy câu mới:** chuyển đến thẻ lượt vừa gửi, không buộc người dùng cuộn qua tất cả lượt cũ.

Không đổi cấu trúc bảng hoặc tạo migration mới. Không sửa hàng dữ liệu trong CSDL người dùng khi tạo bản bàn giao. Bộ cài từng bước, môi trường ảo và dữ liệu cá nhân không nằm trong gói mã nguồn mới.

## Kiểm tra tự động

- Môi trường: Python 3.12.14, Django 5.2.19, Pillow 12.3.0, sklearn 1.6.1, numpy 2.1.3, scipy 1.16.3, joblib 1.6.0.
- 79 kiểm thử ban đầu đã chạy đạt trước khi sửa.
- Sau sửa: 93 kiểm thử đạt, gồm 14 kiểm thử hồi quy mới trong `support/test_review.py`.
- `manage.py check`: không phát hiện vấn đề.
- `manage.py makemigrations --check --dry-run`: không có thay đổi model.

Kiểm thử mới bao gồm quyền sửa/chọn thiết bị, bước thêm thiết bị rồi tạo phiên, POST rỗng, đăng nhập giữ đích, lọc/phân trang, tìm không dấu, loại bài/nguồn không hợp lệ, không đổi sai trạng thái nguy hiểm, giữ nguồn và xử lý cờ nguy hiểm phát sinh trong khi mô hình trả lời.

## Kiểm tra qua trình duyệt

Dùng CSDL demo riêng, không dùng tài khoản hoặc ảnh của người dùng:

- Đã xem và kiểm tra trực quan trang tổng quan, lịch sử, chi tiết, màn hình đăng nhập, kho kiến thức, hướng dẫn và hội thoại trên trình duyệt desktop.
- Đã gửi mô tả màn hình đen, nhận bước Ctrl + Alt + Delete; bấm nút điền nhanh Có và gửi, xác nhận chuyển tới Windows Explorer và tới đúng lượt mới.
- Đã bắt đầu kịch bản màn hình đen, chọn đã thử vẫn lỗi rồi Có, xác nhận nhánh và lịch sử được lưu.
- Đã tìm `man hinh den`, nhận đúng bài màn hình đen trong kho kiến thức.

Chưa kiểm tra thực tế trên điện thoại, Windows/PyCharm của người dùng hoặc GPU RTX 3050. Các ca gọi Ollama trong kiểm thử được giả lập; không suy ra chất lượng câu trả lời của mô hình thật từ số kiểm thử đạt.

## Kiểm tra công cụ cập nhật

Đã cập nhật trên bản sao của chính ZIP người dùng gửi: CSDL, ảnh và khóa local có SHA256 giữ nguyên trước/sau. Chạy lại không chép lại tệp đã giống bản phát hành. Đã chạy lại toàn bộ 93 kiểm thử trên bản cập nhật này và đạt. `pip check` không báo xung đột trong môi trường kiểm tra.

## Giới hạn còn lại

- Mô hình phân loại 40 mẫu là bản minh họa; chưa đủ dữ liệu kiểm định ngoài thực tế. Không gắn phần trăm chẩn đoán cho sản phẩm.
- Điều phối hội thoại sâu vẫn chủ yếu ở màn hình đen. Kịch bản có nút chọn và hội thoại là hai cách tương tác; các lựa chọn kịch bản có thể được hội thoại tiếp nhận, nhưng việc mở kịch bản mới không tự chuyển toàn bộ câu tự do thành đáp án có cấu trúc. Nếu đã làm bước nào, chọn kết quả đã biết.
- Chưa có OCR/phân tích ảnh, kiểm thử tải, triển khai production, chức năng cửa hàng hoặc đánh giá thực tế về chẩn đoán linh kiện.
- CSDL mẫu cài mới chỉ có 3 bài xuất bản. Bài nháp cần được kiểm tra nội dung và nguồn trước khi duyệt; bản sửa giao diện không tự xuất bản thêm.
- Các kiểm tra quyền ở giao diện người dùng không hạn chế quyền quản trị Django được cấp có chủ đích.

## Kiểm tra nhanh sau khi cập nhật trên máy bạn

1. Đăng nhập tài khoản cũ, kiểm tra thiết bị và các phiên vẫn còn.
2. Tìm và lọc một phiên, mở chi tiết, lưu nhật ký rồi tải lại trang.
3. Tạo phiên từ một thiết bị đã có; thử sửa tên/model ở trang thiết bị.
4. Gửi mô tả màn hình đen trong hội thoại, tiếp tục bằng kết quả thực tế.
5. Dùng một phiên mô phỏng có dấu hiệu nguy hiểm, kiểm tra không hiện thao tác tự xử lý và không đổi thành Đã khắc phục.
6. Đặt chế độ ollama trên máy đang chạy Ollama, kiểm tra nhãn của từng lượt và nguồn; khi không kết nối được phải thấy thông báo dùng tra cứu.
