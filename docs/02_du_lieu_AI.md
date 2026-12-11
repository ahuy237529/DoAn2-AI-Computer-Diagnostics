> Tài liệu định hướng của giai đoạn đầu. Xem README.md và docs/04_thay_doi_va_kiem_thu.md để biết chức năng, cách chạy và kết quả kiểm tra của bản hiện tại.

# Chuẩn bị dữ liệu AI

## Hai kho riêng

1. Dữ liệu phân loại: câu mô tả triệu chứng, nhãn, mã tình huống gốc, nguồn, phiên bản nhãn và người kiểm tra.
2. Kho kiến thức: điều kiện áp dụng, triệu chứng, câu hỏi, bước kiểm tra, kết quả mong đợi, điều kiện dừng và tài liệu nguồn.

Tệp CSV đi kèm chỉ có 8 ví dụ tự biên soạn để minh họa schema. Không dùng nó để công bố chất lượng mô hình. Chưa có bộ dữ liệu thực nghiệm trong bản nguồn.

## Quy tắc nhãn dự kiến

| Nhãn | Khi dùng |
|---|---|
| power | Không có dấu hiệu lên nguồn; phải phân biệt với máy lên nguồn nhưng không hiện hình |
| display | Có dấu hiệu đang hoạt động nhưng hiển thị bất thường |
| stop_error | Có mã dừng/thông báo Windows dừng đột ngột |
| boot | Có nguồn, mắc ở giai đoạn khởi động và không vào Windows |
| network | Trục trặc kết nối mạng là vấn đề chính |
| audio | Trục trặc âm thanh là vấn đề chính |
| performance | Chậm/nhiệt/quạt là vấn đề chính, chưa đủ căn cứ kết luận phần cứng |
| update | Mô tả trực tiếp lỗi trong cập nhật Windows |

Một mô tả có thể có nhiều triệu chứng. Nếu không có nhóm chính rõ ràng, đánh dấu cần kiểm tra nhãn; không ép nhãn theo từ khóa. Chọn cách xử lý mơ hồ trước khi chốt dataset. Ví dụ boot loop có thể đi kèm stop_error; nhãn phụ chỉ lưu nếu thiết kế hỗ trợ đa nhãn.

## Thu thập và chia tập

- Biên soạn từ tình huống/tài liệu có quyền sử dụng; ghi nguồn và không đưa dữ liệu cá nhân vào mẫu.
- Có thể dùng AI gợi ý diễn đạt nhưng phải đánh dấu là tổng hợp và kiểm tra thủ công. Không coi các câu diễn đạt lại là tình huống độc lập.
- Mốc thử nghiệm dự kiến: 50–100 tình huống độc lập mỗi nhóm nếu khả thi; đây là mục tiêu chuẩn bị, chưa phải dữ liệu đã có và không bảo đảm chất lượng.
- Gộp câu gần trùng và bản diễn đạt lại theo `scenario_id` TRƯỚC khi chia tập.
- Chia theo nhóm tình huống khoảng 70/15/15; kiểm tra mỗi nhãn xuất hiện trong các tập. Giữ tập test cố định.
- Chỉ fit TF-IDF và mọi bước học tham số trên train; chọn siêu tham số/ngưỡng bằng validation.
- Test nên có mô tả ngoài 8 nhóm, thiếu thông tin, không dấu, lỗi chính tả và nhiều triệu chứng.

## Thực nghiệm

Baseline: TF-IDF + Logistic Regression. So sánh SVM hoặc mô hình tiếng Việt khi đủ dữ liệu và thời gian. Không train LLM từ đầu.

Đo Accuracy, Macro-F1, Precision/Recall theo nhãn, ma trận nhầm lẫn, thời gian suy luận và các ví dụ sai. Đo thêm khả năng từ chối kết luận khi thiếu dữ liệu. Không chuyển điểm từ khóa của bản 0.1 thành phần trăm tin cậy.

Đầu ra giai đoạn AI: dataset có phiên bản; notebook Kaggle tái chạy được; danh sách sample/group dùng cho mỗi tập; pipeline vectorizer+classifier; mapping nhãn; metrics JSON; mô tả giới hạn. Chỉ nạp mô hình do chính mình tạo và kiểm soát, không nạp tệp pickle/joblib không rõ nguồn.
