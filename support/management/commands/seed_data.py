from datetime import date
from django.core.management.base import BaseCommand
from support.models import Category, Article


class Command(BaseCommand):
    help = "Tạo 8 nhóm và 3 bài tham khảo mẫu. Không tạo tài khoản hoặc cửa hàng giả."

    def handle(self, *args, **kwargs):
        groups = {
            "Hiển thị": "màn hình đen\nkhông hiển thị\nblack screen",
            "Màn hình dừng / mã lỗi": "màn hình xanh\nblue screen\nstop code\nbsod",
            "Khởi động": "không vào windows\nkhông khởi động được\nboot device\nboot loop",
            "Nguồn": "không lên nguồn\nkhông có đèn nguồn",
            "Mạng": "wifi\nwi-fi\nkhông có internet",
            "Âm thanh": "mất âm thanh\nkhông có tiếng",
            "Hiệu năng / nhiệt độ": "máy chậm\nmáy nóng\nquạt kêu",
            "Cập nhật": "lỗi cập nhật\nwindows update",
        }
        for name, keywords in groups.items():
            Category.objects.get_or_create(name=name, defaults={"keywords": keywords})
        samples = [
            (
                "Hiển thị",
                "Màn hình đen: xác minh tình trạng hiển thị",
                "Áp dụng khi máy có dấu hiệu đang hoạt động nhưng không hiển thị. Không kết luận hỏng màn hình hoặc GPU từ mô tả.",
                "Có đèn nguồn hoặc tiếng quạt không?\nBạn có thấy logo lúc bật máy không?\nMàn hình tích hợp hay màn hình ngoài?",
                "Ghi nhận đèn nguồn, quạt và thời điểm mất hình.\nNếu dùng màn hình ngoài, kiểm tra màn hình có điện và đang chọn đúng đầu vào.\nNếu Windows vẫn hoạt động, có thể thử tổ hợp Windows + Ctrl + Shift + B một lần và ghi lại có thay đổi hay không.\nNếu vẫn không hiển thị, dừng ở bước quan sát và nhờ kỹ thuật viên kiểm tra.",
                "https://support.microsoft.com/en-us/windows/hardware/display-graphics/troubleshooting-blank-screens-in-windows",
            ),
            (
                "Màn hình dừng / mã lỗi",
                "Ghi nhận mã lỗi khi Windows dừng đột ngột",
                "Áp dụng khi xuất hiện màn hình dừng hoặc mã lỗi. Màu nền không đủ để xác định nguyên nhân; cần mã lỗi và ngữ cảnh.",
                "Mã lỗi chính xác là gì?\nLỗi xảy ra một lần hay lặp lại?\nTrước lỗi có thay đổi phần mềm hoặc thiết bị không?",
                "Chụp hoặc chép nguyên văn mã dừng và thông báo.\nGhi lại tác vụ đang thực hiện khi lỗi xuất hiện.\nNếu máy vào lại Windows được, lưu công việc quan trọng và sao lưu dữ liệu trước khi thử xử lý thêm.\nNếu lỗi tiếp tục lặp lại, chuyển mã lỗi và lịch sử cho kỹ thuật viên.",
                "https://support.microsoft.com/en-us/windows/experience/performance-optimization/troubleshooting-windows-unexpected-restarts-and-stop-code-errors",
            ),
            (
                "Khởi động",
                "Không vào Windows: ghi nhận giai đoạn lỗi",
                "Bài này chỉ hỗ trợ thu thập thông tin ban đầu. Tài liệu nguồn có phần nâng cao dành cho người có chuyên môn.",
                "Máy dừng trước hay sau logo?\nCó thông báo boot device hoặc mã lỗi không?\nDữ liệu đã được sao lưu chưa?",
                "Ghi nhận máy có lên nguồn, hiện logo và hiện màn hình đăng nhập hay không.\nChụp thông báo và ghi lại thay đổi gần đây.\nChuyển thông tin cho kỹ thuật viên nếu máy không vào được hệ điều hành; không tự định dạng ổ hoặc sửa phân vùng theo suy đoán.",
                "https://learn.microsoft.com/en-us/troubleshoot/windows-client/performance/windows-boot-issues-troubleshooting",
            ),
        ]
        for group, title, summary, questions, steps, url in samples:
            Article.objects.get_or_create(
                title=title,
                defaults={
                    "category": Category.objects.get(name=group),
                    "summary": summary,
                    "questions": questions,
                    "steps": steps,
                    "source_url": url,
                    "reviewed_on": date(2026, 11, 16),
                    "published": True,
                },
            )
        self.stdout.write(
            self.style.SUCCESS(
                "Đã chuẩn bị 8 nhóm lỗi và 3 bài mẫu; chạy lại không nhân đôi dữ liệu."
            )
        )
