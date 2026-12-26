# ĐỒ ÁN 2 – HỆ THỐNG HỖ TRỢ CHẨN ĐOÁN VÀ KHẮC PHỤC LỖI MÁY TÍNH TÍCH HỢP AI

## 1. Giới thiệu đề tài

Hệ thống hỗ trợ người dùng nhận diện các nhóm lỗi máy tính, tra cứu kiến thức kỹ thuật, kiểm tra thông số hệ thống và đề xuất hướng khắc phục thông qua mô hình Hybrid AI.

Ứng dụng được xây dựng bằng Python trên nền tảng Django, sử dụng SQLite để lưu trữ dữ liệu và Ollama Qwen2.5:7b để xử lý hội thoại AI tại máy tính cá nhân.

## 2. Các chức năng chính

- Đăng ký, đăng nhập và phân quyền người dùng.
- Dashboard thống kê tổng quan.
- Quản lý thông tin thiết bị.
- Quản lý phiên hỗ trợ và lịch sử xử lý sự cố.
- Phân loại triệu chứng máy tính bằng Machine Learning.
- Chatbot AI hỗ trợ hội thoại nhiều lượt.
- Tra cứu kho kiến thức bằng TF-IDF theo hướng RAG.
- Thu thập thông số máy tính bằng Psutil.
- Phân tích tình trạng máy tính bằng Ollama.
- Lưu trữ lịch sử kiểm tra và chẩn đoán.
- Hướng dẫn xử lý sự cố có căn cứ và cảnh báo an toàn.

## 3. Công nghệ sử dụng

| Công nghệ | Mục đích |
|---|---|
| Python 3.13 | Ngôn ngữ lập trình |
| Django | Web Framework |
| SQLite | Cơ sở dữ liệu |
| HTML, CSS, JavaScript | Xây dựng giao diện |
| Scikit-learn | Machine Learning và TF-IDF |
| Ollama | Nền tảng chạy LLM local |
| Qwen2.5:7b | Mô hình ngôn ngữ lớn |
| Psutil | Thu thập thông số hệ thống |
| Joblib | Lưu và nạp mô hình |
| PyCharm | Môi trường phát triển |

## 4. Kiến trúc AI

Hệ thống kết hợp Machine Learning, Rule-based, Retrieval-Augmented Generation, lịch sử hội thoại và thông số hệ thống để hỗ trợ quá trình chẩn đoán.

Bộ dữ liệu ban đầu gồm 400 mẫu triệu chứng thuộc tám nhóm lỗi. Sau quá trình rà soát sơ bộ, 379 mẫu được chấp nhận để phục vụ thực nghiệm phát triển mô hình.

Các nhóm lỗi gồm:

1. Nguồn.
2. Hiển thị.
3. Màn hình xanh.
4. Khởi động.
5. Mạng.
6. Âm thanh.
7. Hiệu năng.
8. Cập nhật Windows.

Qwen2.5:7b là mô hình có sẵn được tích hợp thông qua Ollama, không được huấn luyện lại trong phạm vi đồ án.

## 5. Yêu cầu môi trường

- Windows và Python 3.13.
- Git.
- Ollama.
- Đủ RAM và dung lượng ổ đĩa để chạy Qwen2.5:7b.
- PyCharm hoặc trình soạn thảo mã nguồn tương đương.

## 6. Hướng dẫn cài đặt

Tải repository từ GitHub và mở Terminal tại thư mục chứa manage.py.

Tạo môi trường ảo:

    py -3.13 -m venv .venv

Cài đặt thư viện:

    .\.venv\Scripts\python.exe -m pip install -r requirements.txt

Khởi tạo cơ sở dữ liệu mới:

    .\.venv\Scripts\python.exe manage.py migrate
    .\.venv\Scripts\python.exe manage.py loaddata data/knowledge_fixture.json

Nếu không có knowledge_fixture.json, sử dụng lệnh seed_data để tạo kho kiến thức mẫu:

    .\.venv\Scripts\python.exe manage.py seed_data

Tạo tài khoản quản trị:

    .\.venv\Scripts\python.exe manage.py createsuperuser

Cài đặt Ollama từ https://ollama.com/ và tải mô hình:

    ollama pull qwen2.5:7b

## 7. Cấu hình và khởi động hệ thống

Thực hiện trong PowerShell:

    $env:PYTHONUTF8="1"
    $env:PYTHONIOENCODING="utf-8"
    $env:DOAN2_AI_MODE="on"
    $env:DOAN2_CHAT_MODE="ollama"
    $env:DOAN2_CHAT_MODEL="qwen2.5:7b"
    $env:DOAN2_OLLAMA_URL="http://127.0.0.1:11434"
    $env:DOAN2_OLLAMA_TIMEOUT="180"
    $env:DOAN2_OLLAMA_NUM_CTX="8192"
    $env:DOAN2_OLLAMA_NUM_PREDICT="768"

Kiểm tra hệ thống:

    .\.venv\Scripts\python.exe manage.py check
    .\.venv\Scripts\python.exe manage.py check_ai_model
    .\.venv\Scripts\python.exe manage.py check_chat_backend --ping

Khởi động website:

    .\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000

Truy cập http://127.0.0.1:8000/

## 8. Kiểm thử

Chạy bộ kiểm thử tự động:

    .\.venv\Scripts\python.exe manage.py test

Django sử dụng cơ sở dữ liệu kiểm thử riêng, không làm mất dữ liệu người dùng đang sử dụng.

## 9. Giới hạn của hệ thống

- Kết quả chẩn đoán mang tính hỗ trợ, không thay thế kỹ thuật viên.
- Bộ dữ liệu huấn luyện chủ yếu là dữ liệu minh họa, chưa đại diện đầy đủ cho các trường hợp sự cố thực tế.
- Chất lượng phản hồi AI phụ thuộc vào mô hình, kho kiến thức và tài nguyên máy tính.
- Psutil thu thập thông số của máy chạy backend Django.
- Chức năng kiểm tra máy tính được giới hạn cho quản trị viên local.
- Hệ thống không tự động thực thi các thao tác sửa lỗi hoặc xóa dữ liệu.
- Ứng dụng được thiết kế chạy local, chưa được cấu hình để triển khai công khai trên Internet.

## 10. Tài liệu tham khảo

- Django: https://docs.djangoproject.com/
- Scikit-learn: https://scikit-learn.org/
- Ollama: https://ollama.com/
- Qwen2.5: https://ollama.com/library/qwen2.5
- Psutil: https://psutil.readthedocs.io/
- Microsoft Support: https://support.microsoft.com/

## 11. Thông tin đồ án

- Học phần: Đồ án 2.
- Đề tài: Xây dựng hệ thống hỗ trợ chẩn đoán và khắc phục lỗi máy tính tích hợp AI.
- Sinh viên thực hiện: Nguyễn Anh Huy.
- Mã số sinh viên: 237529.
- Video demo: [Đường dẫn video].
## Trải nghiệm hệ thống trực tuyến

Website được triển khai trên nền tảng Render, cho phép
người dùng truy cập trực tiếp mà không cần cài đặt PyCharm.

**Website Demo:**
[Truy cập hệ thống AI Computer Diagnostics](https://doan2-ai-computer-diagnostics.onrender.com/)
- Tài khoản demo: demo
- Mật khẩu: Demo@123

### Hướng dẫn trải nghiệm

1. Truy cập đường link website Demo.
2. Đăng ký hoặc đăng nhập vào hệ thống.
3. Thêm thông tin thiết bị máy tính.
4. Tạo phiên hỗ trợ và nhập triệu chứng lỗi.
5. Xem kết quả phân loại và hướng dẫn khắc phục.
6. Tra cứu kho kiến thức và sử dụng Chatbot hỗ trợ.

### Công nghệ sử dụng

- Python, Django, HTML, CSS, JavaScript.
- Scikit-learn: phân loại lỗi máy tính.
- TF-IDF: truy xuất tài liệu RAG.
- Ollama Qwen2.5:7b: Chatbot AI cục bộ.
- Psutil: thu thập thông số hệ thống.
- SQLite: cơ sở dữ liệu Localhost.
- PostgreSQL: cơ sở dữ liệu trực tuyến.
- Render, Gunicorn, WhiteNoise: triển khai website.

### Kết quả thực nghiệm Machine Learning

| Chỉ số | Kết quả |
| --- | ---: |
| Accuracy | 90,74% |
| Macro Precision | 91,85% |
| Macro Recall | 89,35% |
| Macro F1-score | 89,45% |

### Các phiên bản mã nguồn

| Nhánh | Nội dung |
| --- | --- |
| main | Phiên bản chính thức chạy Localhost |
| deploy-demo | Phiên bản triển khai trên Render |

### Lưu ý về phiên bản trực tuyến

- Render miễn phí có thể mất thêm thời gian khởi động
  khi website không được truy cập trong một khoảng thời gian.
- Chatbot online sử dụng chế độ truy xuất kho kiến thức.
- Để trải nghiệm đầy đủ mô hình Qwen2.5:7b và kiểm tra
  phần cứng bằng Psutil, vui lòng sử dụng phiên bản Localhost.
- Kết quả chẩn đoán mang tính chất hỗ trợ tham khảo.


