import json
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "symptoms_draft.jsonl"

# Dữ liệu tình huống bổ sung
NEW_DATA = {
    "power": [
        ("power_battery", "Laptop chỉ bật được khi cắm sạc, rút sạc ra thì tắt ngay."),
        (
            "power_charging_port",
            "Đầu cắm sạc phải giữ đúng góc mới xuất hiện đèn báo sạc.",
        ),
        ("power_adapter", "Máy không nhận điện từ bộ sạc mới và pin tiếp tục giảm."),
        (
            "power_battery",
            "Windows nhận diện pin nhưng phần trăm pin không tăng dù đang cắm sạc.",
        ),
        ("power_no_sign", "Máy bàn không có đèn nguồn sau khi mất điện đột ngột."),
    ],
    "display": [
        (
            "display_artifacts",
            "Màn hình xuất hiện nhiều sọc màu dọc khi sử dụng Windows.",
        ),
        (
            "display_resolution",
            "Hình ảnh trên màn hình bị kéo giãn sau khi thay đổi độ phân giải.",
        ),
        ("display_brightness", "Không thể điều chỉnh độ sáng màn hình laptop."),
        (
            "display_external",
            "Windows không phát hiện màn hình thứ hai qua cổng DisplayPort.",
        ),
        ("display_flicker", "Màn hình chớp tắt khi thay đổi tần số quét."),
    ],
    "stop_error": [
        ("stop_dpc", "Windows hiện màn hình xanh DPC_WATCHDOG_VIOLATION."),
        ("stop_system_service", "Máy xuất hiện mã dừng SYSTEM_SERVICE_EXCEPTION."),
        (
            "stop_page_fault",
            "Windows khởi động lại với lỗi PAGE_FAULT_IN_NONPAGED_AREA.",
        ),
        (
            "stop_video_tdr",
            "Khi chạy trò chơi, Windows hiện mã dừng VIDEO_TDR_FAILURE.",
        ),
        ("stop_whea", "Máy hiện màn hình xanh WHEA_UNCORRECTABLE_ERROR."),
    ],
    "boot": [
        ("boot_bcd", "Khi bật máy xuất hiện lỗi Boot Configuration Data 0xc000000f."),
        ("boot_no_device", "Máy báo Operating System Not Found trước khi vào Windows."),
        ("boot_recovery", "Máy chỉ vào màn hình Windows Recovery mỗi lần khởi động."),
        (
            "boot_logo_loop",
            "Máy treo ở logo Windows và không xuất hiện màn hình đăng nhập.",
        ),
        ("boot_pxe", "Máy liên tục thử khởi động qua mạng PXE thay vì vào Windows."),
    ],
    "network": [
        (
            "network_dns",
            "Truy cập được địa chỉ IP nhưng không phân giải được tên miền.",
        ),
        ("network_dhcp", "Máy nhận địa chỉ IPv4 169.254.x.x và không vào được mạng."),
        ("network_ethernet", "Windows báo Network cable unplugged dù đã cắm dây mạng."),
        (
            "network_gateway",
            "Trình khắc phục sự cố báo Default gateway is not available.",
        ),
        (
            "network_authentication",
            "Laptop báo không thể kết nối Wi-Fi sau khi nhập mật khẩu.",
        ),
    ],
    "audio": [
        (
            "audio_microphone",
            "Microphone không thu được giọng nói trong ứng dụng ghi âm.",
        ),
        (
            "audio_bluetooth",
            "Tai nghe Bluetooth đã kết nối nhưng không phát được nhạc.",
        ),
        ("audio_channel", "Tai nghe chỉ phát âm thanh ở một bên khi kết nối máy tính."),
        ("audio_service", "Windows báo dịch vụ âm thanh không hoạt động."),
        ("audio_volume", "Âm lượng loa rất nhỏ dù đã tăng lên mức tối đa."),
    ],
    "performance": [
        ("perf_cpu", "Task Manager báo CPU sử dụng 100% dù chỉ mở ứng dụng nhẹ."),
        ("perf_memory", "RAM gần đầy và máy phản hồi chậm khi chuyển ứng dụng."),
        ("perf_disk", "Task Manager hiển thị Disk 100% trong thời gian dài."),
        (
            "perf_thermal",
            "Hiệu năng giảm rõ rệt khi laptop nóng lên trong lúc làm việc.",
        ),
        (
            "perf_background",
            "Nhiều tiến trình chạy nền làm máy chậm ngay sau đăng nhập.",
        ),
    ],
    "update": [
        ("update_error", "Windows Update báo lỗi 0x800f081f khi cài bản cập nhật."),
        (
            "update_storage",
            "Không thể cập nhật Windows vì thiếu dung lượng ổ hệ thống.",
        ),
        ("update_service", "Windows Update báo dịch vụ cập nhật chưa hoạt động."),
        (
            "update_rollback",
            "Windows báo không thể hoàn tất cập nhật và đang hoàn tác thay đổi.",
        ),
        (
            "update_compatibility",
            "Trình cập nhật Windows báo thiết bị chưa đáp ứng yêu cầu tương thích.",
        ),
    ],
}

# Đọc dữ liệu hiện tại
with DATA_PATH.open("r", encoding="utf-8") as file:
    rows = [json.loads(line) for line in file if line.strip()]

existing_texts = {row["text"].strip().casefold() for row in rows}

sample_ids = {row["sample_id"] for row in rows}
scenario_ids = {row["scenario_id"] for row in rows}

next_id = 1
added = 0

# Bổ sung dữ liệu mới
for label, examples in NEW_DATA.items():

    for family_id, text in examples:

        normalized = text.strip().casefold()

        if normalized in existing_texts:
            continue

        while f"S{next_id:03d}" in sample_ids or f"SC{next_id:03d}" in scenario_ids:
            next_id += 1

        sample_id = f"S{next_id:03d}"
        scenario_id = f"SC{next_id:03d}"

        rows.append(
            {
                "sample_id": sample_id,
                "scenario_id": scenario_id,
                "family_id": family_id,
                "text": text,
                "label": label,
                "origin": "ai_authored_illustration",
                "review_status": "pending",
                "reviewer": "",
                "review_note": "",
                "reference_url": "",
            }
        )

        existing_texts.add(normalized)
        sample_ids.add(sample_id)
        scenario_ids.add(scenario_id)
        added += 1

# Ghi dữ liệu vào file tạm trước khi thay thế
temp_path = DATA_PATH.with_suffix(".tmp")

with temp_path.open("w", encoding="utf-8") as file:
    for row in rows:
        file.write(json.dumps(row, ensure_ascii=False) + "\n")

temp_path.replace(DATA_PATH)

# Thống kê kết quả
print("=" * 50)
print("MO RONG DU LIEU THANH CONG")
print("=" * 50)

print("So mau bo sung:", added)
print("Tong so mau:", len(rows))

print("\nPhan bo nhan:")

for label, count in sorted(Counter(row["label"] for row in rows).items()):
    print(f"{label}: {count}")

print("\nTrang thai kiem duyet:")
print(Counter(row["review_status"] for row in rows))

print("\nFile:", DATA_PATH)
