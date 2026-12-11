"""Extend the 80-row draft to 400 rows; all additions are synthetic and pending."""

import json
import shutil
from pathlib import Path
from collections import Counter
import unicodedata

# Each line: family ID | four related but distinct illustrative observations.
BANK = """
power_no_sign|Máy bàn không có dấu hiệu bật sau khi chuyển sang ổ điện khác.|Nút nguồn trên thùng máy không phản hồi, đèn nguồn không sáng.|Máy tính im lặng hoàn toàn sau kỳ nghỉ dài dù đã cắm điện.|Laptop không có đèn hay tiếng quạt sau khi nhấn nút nguồn nhiều lần.
power_adapter|Đèn báo trên bộ sạc không sáng ngay cả khi chưa nối laptop.|Laptop báo công suất bộ sạc không đủ để nạp pin.|Bộ sạc USB-C của máy không được nhận dù điện thoại nhận sạc.|Máy chỉ nhận sạc khi dùng bộ nguồn chính hãng có đúng công suất.
power_battery|Pin tụt từ 60 phần trăm xuống 0 rồi máy tắt.|Laptop báo không phát hiện pin dù vẫn chạy bằng điện lưới.|Pin báo đầy nhưng máy tắt sau vài phút dùng pin.|Laptop chỉ sạc pin đến 40 phần trăm rồi dừng bất thường.
power_charging_port|Đèn sạc tắt bật khi chạm nhẹ vào đầu cắm.|Cổng sạc USB-C thứ nhất không nhận điện nhưng cổng thứ hai nhận.|Giắc nguồn bị lỏng, máy thường chuyển sang dùng pin.|Máy ngừng sạc khi đầu nối nguồn dịch chuyển.
power_shutdown|Máy bàn mất điện ngay khi bật, chưa kịp hiện logo.|Laptop tắt hẳn khi chuyển từ nguồn AC sang pin.|Máy mất nguồn ngẫu nhiên ngay cả khi đang ở BIOS.|Máy vừa bật đèn nguồn đã tắt, không xuất hiện mã dừng.
power_button|Nút bật máy bị kẹt và không nhả về vị trí cũ.|Phải bấm nút nguồn nhiều lần mới có đèn báo.|Nút nguồn ngoài thùng máy không phản hồi nhưng nút trên bo mạch hoạt động.|Laptop có đèn sạc nhưng nút bật không phản hồi.
power_sleep|Máy không có phản hồi khi bấm nút nguồn để đánh thức, đèn ngủ vẫn nhấp nháy.|Laptop không thức dậy sau khi đóng mở nắp, đèn nguồn tắt.|Máy mất nguồn khi chuyển sang chế độ ngủ và phải bật lại.|Máy không phản ứng với thao tác đánh thức dù pin còn đầy.
power_ac_supply|Ổ cắm điện đang dùng không cấp điện cho máy bàn.|Máy bàn không lên nguồn khi cắm qua bộ lưu điện đang báo lỗi.|Dây nguồn AC bị lỏng khiến đèn máy tắt đột ngột.|Máy không có điện khi dùng ổ chia nguồn nhưng bật được khi cắm trực tiếp.
power_battery_detection|BIOS báo battery not installed trong khi pin vẫn gắn trong máy.|Biểu tượng pin biến mất và laptop chỉ hoạt động khi có sạc.|Máy báo pin không được hỗ trợ ngay sau khi thay pin.|Thông tin pin hiển thị unavailable dù máy đang dùng nguồn AC.
power_charging_limit|Pin không nạp vượt 80 phần trăm dù cắm sạc nhiều giờ.|Laptop dừng sạc ở 60 phần trăm sau khi bật chế độ bảo vệ pin.|Pin báo plugged in not charging ở mức 50 phần trăm.|Máy ngừng nạp pin ở mức giới hạn đã đặt trong BIOS.
display_blank_after_login|Sau khi nhập mật khẩu, màn hình đen nhưng vẫn mở được Task Manager.|Màn hình nền không xuất hiện sau khi đăng nhập, con trỏ vẫn di chuyển.|Chỉ thấy màn hình đen sau khi thoát ứng dụng toàn màn hình, máy vẫn có tiếng.|Màn hình tối sau khi đăng nhập tài khoản này nhưng tài khoản khác có hình.
display_external|Màn hình HDMI báo không tín hiệu khi laptop đã vào desktop.|Màn hình phụ chỉ hiện hình khi dùng cổng khác.|Máy nhận màn hình ngoài trong Settings nhưng màn hình đó vẫn đen.|Màn hình ngoài không có hình khi nối qua dock, màn hình trong vẫn bình thường.
display_flicker|Màn hình nhấp nháy khi chạy bằng pin nhưng ổn khi cắm điện.|Hình ảnh chớp liên tục sau khi cập nhật driver đồ họa.|Màn hình phụ chớp đen mỗi khi mở ứng dụng toàn màn hình.|Màn hình nhấp nháy ở 144 Hz nhưng ổn định tại 60 Hz.
display_artifacts|Hình ảnh có các ô vuông màu khi phát video.|Màn hình xuất hiện sọc ngang ngay cả trong BIOS.|Màu sắc bị vỡ thành các mảng khi kéo cửa sổ.|Một vùng màn hình xuất hiện các điểm ảnh sáng cố định.
display_resolution|Windows chỉ cho chọn độ phân giải 1024x768 trên màn hình Full HD.|Chữ và biểu tượng bị mờ sau khi chỉnh tỷ lệ hiển thị.|Hình bị cắt mất mép trên màn hình TV nối HDMI.|Màn hình xoay ngang sai hướng sau khi đổi thiết lập.
display_brightness|Thanh chỉnh sáng biến mất trong Settings.|Độ sáng tự thay đổi dù người dùng giữ nguyên cài đặt.|Màn hình rất tối nhưng vẫn nhìn thấy hình khi chiếu đèn.|Phím tăng giảm sáng không làm thay đổi hình ảnh.
display_color|Màn hình có ám vàng sau khi bật chế độ ban đêm.|Màu sắc trở thành đen trắng trong tất cả ứng dụng.|Hình bị nhạt màu khi bật HDR.|Màn hình phụ hiển thị màu khác rõ rệt so với màn hình chính.
display_layout|Con trỏ chạy sang màn hình phụ theo hướng ngược với vị trí đặt màn hình.|Windows chỉ nhân đôi hình trong khi cần mở rộng desktop.|Màn hình phụ hiển thị dọc dù đang đặt ngang.|Cửa sổ mở ngoài vùng nhìn thấy sau khi tháo màn hình thứ hai.
display_backlight|Màn hình laptop tối một nửa trong khi ảnh chụp màn hình bình thường.|Đèn nền màn hình tắt vài giây rồi sáng lại.|Màn hình trong không có hình rõ nhưng màn hình ngoài hoạt động.|Màn hình có vùng tối cố định ở một góc.
display_refresh|Windows không cho chọn tần số quét tối đa của màn hình.|Hình chuyển động bị xé khi chơi game nhưng không có mã lỗi dừng.|Màn hình báo out of range sau khi đổi chế độ hiển thị.|Hình ảnh bị giật khi cuộn dù CPU và RAM không đầy.
stop_memory|Máy báo MEMORY_MANAGEMENT sau khi mở nhiều chương trình.|Màn hình xanh MEMORY_MANAGEMENT xuất hiện ngay sau đăng nhập.|Windows ghi mã dừng MEMORY_MANAGEMENT sau khi thức dậy.|Mã MEMORY_MANAGEMENT xuất hiện khi giải nén tệp lớn.
stop_critical|Windows dừng với CRITICAL_PROCESS_DIED khi mở File Explorer.|Màn hình xanh CRITICAL_PROCESS_DIED xuất hiện sau vài phút sử dụng.|Máy báo CRITICAL_PROCESS_DIED lúc chuyển tài khoản.|Windows hiện mã CRITICAL_PROCESS_DIED sau khi thoát chế độ ngủ.
stop_irql|Màn hình xanh IRQL_NOT_LESS_OR_EQUAL xuất hiện khi cắm thiết bị USB.|Windows báo IRQL_NOT_LESS_OR_EQUAL trong lúc chơi game.|Máy dừng với IRQL_NOT_LESS_OR_EQUAL sau khi bật Wi-Fi.|Mã IRQL_NOT_LESS_OR_EQUAL xuất hiện khi chạy ứng dụng sao lưu.
stop_dpc|Máy dừng với DPC_WATCHDOG_VIOLATION khi sao chép dữ liệu.|Windows hiện DPC_WATCHDOG_VIOLATION sau khi cắm ổ ngoài.|Mã DPC_WATCHDOG_VIOLATION xuất hiện lúc phát video.|Màn hình xanh DPC_WATCHDOG_VIOLATION xảy ra khi máy đang rảnh.
stop_system_service|Màn hình xanh SYSTEM_SERVICE_EXCEPTION lúc mở trình duyệt.|Máy báo SYSTEM_SERVICE_EXCEPTION sau khi cài driver.|Windows dừng với SYSTEM_SERVICE_EXCEPTION khi gọi video.|Mã SYSTEM_SERVICE_EXCEPTION xuất hiện trong lúc đăng nhập.
stop_page_fault|Máy hiện PAGE_FAULT_IN_NONPAGED_AREA khi mở tệp.|Windows dừng với PAGE_FAULT_IN_NONPAGED_AREA sau khi cắm thiết bị.|Màn hình xanh PAGE_FAULT_IN_NONPAGED_AREA lúc chạy phần mềm đồ họa.|Mã PAGE_FAULT_IN_NONPAGED_AREA xuất hiện trong khi sao lưu.
stop_video_tdr|Máy báo VIDEO_TDR_FAILURE khi phát video độ phân giải cao.|Màn hình xanh VIDEO_TDR_FAILURE lúc chạy ứng dụng 3D.|Windows dừng với VIDEO_TDR_FAILURE sau khi kết nối màn hình ngoài.|Mã VIDEO_TDR_FAILURE xuất hiện khi đổi chế độ đồ họa.
stop_whea|Windows dừng với WHEA_UNCORRECTABLE_ERROR dưới tải nặng.|Màn hình xanh WHEA_UNCORRECTABLE_ERROR khi máy đang rảnh.|Máy báo WHEA_UNCORRECTABLE_ERROR sau khi khởi động lại.|Mã WHEA_UNCORRECTABLE_ERROR xuất hiện trong lúc render.
stop_driver|Windows báo DRIVER_IRQL_NOT_LESS_OR_EQUAL sau khi cắm mạng.|Màn hình xanh DRIVER_IRQL_NOT_LESS_OR_EQUAL lúc dùng Bluetooth.|Máy dừng với DRIVER_IRQL_NOT_LESS_OR_EQUAL khi truyền dữ liệu.|Mã DRIVER_IRQL_NOT_LESS_OR_EQUAL xuất hiện sau khi cài driver mới.
stop_kernel|Máy hiện KERNEL_SECURITY_CHECK_FAILURE khi mở ứng dụng.|Windows báo KERNEL_DATA_INPAGE_ERROR trong lúc đọc tệp.|Màn hình xanh KERNEL_MODE_HEAP_CORRUPTION lúc chạy game.|Máy dừng với mã KERNEL_STACK_INPAGE_ERROR.
boot_no_device|BIOS hiện ổ đĩa nhưng máy báo no operating system.|Máy báo không có thiết bị khởi động sau khi tháo USB.|Máy dừng ở thông báo insert boot media.|Máy hiện Default Boot Device Missing khi bật nguồn.
boot_logo_loop|Máy cứ quay lại logo hãng trước khi hiện màn hình đăng nhập.|Vòng tròn khởi động Windows quay mãi mà không vào desktop.|Máy tự khởi động lại trong giai đoạn tải Windows, không có màn hình xanh.|Máy dừng ở logo Windows sau khi thay đổi thiết lập BIOS.
boot_auto_repair|Automatic Repair báo không thể sửa máy tính.|Máy vào Advanced Options mỗi lần bật.|Windows chỉ hiện Diagnosing your PC rồi quay lại Repair.|Startup Repair thất bại và máy không vào được hệ điều hành.
boot_bcd|Máy báo BCD is missing or contains errors.|Windows Boot Manager hiện lỗi 0xc0000098.|Máy báo thiếu winload.efi trước khi đăng nhập.|Máy hiện Recovery với mã 0xc0000225 khi khởi động.
boot_pxe|Máy báo Start PXE over IPv4 thay vì tải Windows.|Mỗi lần bật máy xuất hiện PXE-E61 media test failure.|Máy thử khởi động mạng IPv6 liên tục.|Máy dừng ở thông báo checking media presence trước khi vào Windows.
boot_recovery|Máy yêu cầu khóa khôi phục BitLocker trước khi vào Windows.|Windows chỉ khởi động được vào Safe Mode.|Máy luôn mở Choose an option thay vì đăng nhập.|Máy báo Your PC needs to be repaired trước khi tải Windows.
boot_firmware|Máy bật lên và tự vào BIOS mỗi lần.|Máy dừng ở màn hình POST với lỗi bàn phím.|Sau khi thay pin CMOS máy luôn yêu cầu vào Setup trước khi khởi động.|Máy báo lỗi Secure Boot violation và không vào hệ điều hành.
boot_order|Máy ưu tiên USB cài đặt thay vì ổ Windows.|Sau khi gắn ổ phụ máy vào nhầm hệ điều hành.|Windows Boot Manager không xuất hiện trong danh sách boot.|Máy chỉ vào Windows khi chọn ổ thủ công ở Boot Menu.
boot_login|Máy dừng ở Please wait trước màn hình đăng nhập.|Windows không hiện ô nhập mật khẩu sau khi tải xong.|Máy quay lại màn hình khóa liên tục khi cố đăng nhập.|Máy treo ở bước Preparing Windows trước khi vào desktop.
boot_disk|Ổ SSD không xuất hiện trong BIOS và máy không vào Windows.|Máy báo disk read error occurred ngay khi bật.|Máy dừng ở thông báo SMART failure trước lúc tải hệ điều hành.|Máy hiện lỗi inaccessible boot device dạng văn bản trước khi vào Windows, không có mã dừng xanh.
network_dns|Trình duyệt báo DNS_PROBE_FINISHED_NXDOMAIN với nhiều website.|Máy báo DNS server not responding nhưng vẫn ping được gateway.|Tên miền nội bộ không phân giải được trên laptop.|Máy truy cập được mạng LAN nhưng truy vấn DNS công cộng hết thời gian.
network_dhcp|Windows báo Wi-Fi doesn't have a valid IP configuration.|Máy không được cấp địa chỉ IP từ router.|Laptop chỉ kết nối được khi đặt IP phù hợp thủ công.|Máy báo xung đột địa chỉ IP với thiết bị khác.
network_ethernet|Cổng Ethernet không sáng đèn liên kết dù dây đã cắm.|Máy chỉ đàm phán kết nối mạng dây ở tốc độ 10 Mbps.|Mạng dây tự mất kết nối khi chạm nhẹ vào giắc RJ45.|Adapter Ethernet biến mất khỏi danh sách kết nối.
network_gateway|Laptop ping được máy trong LAN nhưng không tới được router.|Máy có địa chỉ IP nhưng bảng cấu hình thiếu gateway.|Kết nối mạng chỉ hoạt động trong cùng subnet.|Windows báo lỗi định tuyến khi truy cập Internet qua mạng công ty.
network_authentication|Wi-Fi báo sai mật khẩu dù thiết bị khác dùng cùng mật khẩu được.|Máy không đăng nhập được Wi-Fi doanh nghiệp dùng chứng chỉ.|Kết nối Wi-Fi khách yêu cầu trang đăng nhập nhưng trang không hiện.|Laptop liên tục hỏi lại khóa bảo mật khi kết nối mạng.
network_ssid|Máy chỉ nhìn thấy mạng 2.4 GHz mà không thấy mạng 5 GHz.|Danh sách mạng không hiện SSID của router mới.|Laptop không dò được bất kỳ mạng không dây nào.|Máy không tìm được điểm phát sóng từ điện thoại.
network_no_internet|Windows báo connected no internet trên cả hai trình duyệt.|Máy ping được router nhưng không truy cập được trang web nào.|Internet không hoạt động khi bật cấu hình proxy cũ.|Máy mất truy cập mạng ngoài sau khi ngắt VPN.
network_disconnect|Wi-Fi tự ngắt khi laptop chuyển sang dùng pin.|Kết nối không dây rớt mỗi khi máy thức dậy.|Mạng Wi-Fi ngắt khi di chuyển giữa hai điểm phát.|Kết nối mạng thường mất trong vài giây rồi tự phục hồi.
network_radio|Nút bật Wi-Fi bị mờ trong Settings.|Laptop không thể tắt chế độ máy bay.|Adapter Wi-Fi bị vô hiệu hóa trong Device Manager.|Phím tắt bật radio không dây không có tác dụng.
network_latency|Máy có độ trễ cao khi gọi video dù vẫn kết nối mạng.|Kết nối LAN bị mất gói liên tục khi ping router.|Tốc độ tải trên laptop thấp hơn nhiều so với thiết bị cùng mạng.|Truy cập máy chủ nội bộ chậm bất thường qua Wi-Fi.
audio_output|Loa trong không có tiếng nhưng tai nghe có âm thanh.|Windows chuyển đầu ra sang thiết bị âm thanh không sử dụng.|Loa USB không phát tiếng dù đã chọn làm đầu ra.|Âm thanh chỉ phát từ loa màn hình thay vì loa ngoài.
audio_app|Trình duyệt bị tắt tiếng riêng trong Volume Mixer.|Ứng dụng họp không phát âm thanh nhưng trình nghe nhạc hoạt động.|Game không có tiếng dù âm thanh hệ thống bình thường.|Ứng dụng phát video chọn nhầm thiết bị âm thanh mặc định.
audio_device|Windows báo No audio output device is installed.|Card âm thanh xuất hiện dấu chấm than trong Device Manager.|Tai nghe USB không xuất hiện trong danh sách thiết bị phát.|Thiết bị âm thanh biến mất sau khi máy thức dậy.
audio_distortion|Loa phát tiếng lách tách khi phát âm thanh liên tục.|Tai nghe có tiếng ù ngay cả khi không mở nhạc.|Âm thanh bị méo khi tăng âm lượng vượt mức trung bình.|Loa ngoài phát tiếng rè theo nhịp di chuyển chuột.
audio_microphone|Micro tích hợp không hiện mức tín hiệu khi nói.|Ứng dụng ghi âm báo không có quyền truy cập microphone.|Micro USB thu tiếng rất nhỏ dù đã tăng mức đầu vào.|Windows chọn micro webcam thay vì micro tai nghe.
audio_bluetooth|Tai nghe không dây phát nhạc nhưng mất tiếng khi vào cuộc gọi.|Âm thanh Bluetooth bị ngắt quãng dù thiết bị vẫn kết nối.|Tai nghe kết nối ở chế độ thoại khiến chất lượng nhạc rất thấp.|Windows không cho chọn tai nghe Bluetooth làm đầu ra mặc định.
audio_channel|Loa trái không phát tiếng nhưng loa phải hoạt động.|Âm thanh stereo bị chuyển thành mono ngoài ý muốn.|Mức cân bằng trái phải bị lệch trong Settings.|Hệ thống loa nhiều kênh chỉ phát từ hai loa trước.
audio_service|Windows Audio không khởi động sau khi đăng nhập.|Biểu tượng loa có dấu X và báo dịch vụ âm thanh đã dừng.|Audio Endpoint Builder báo không chạy.|Dịch vụ âm thanh dừng lại mỗi khi đổi thiết bị đầu ra.
audio_volume|Âm lượng tự giảm khi bắt đầu cuộc gọi.|Phím tăng âm lượng không thay đổi mức loa.|Mức âm lượng riêng của ứng dụng bị đặt bằng 0.|Âm lượng tai nghe rất lớn dù thanh âm lượng gần mức thấp nhất.
audio_hdmi|Màn hình HDMI có hình nhưng không xuất hiện thiết bị âm thanh HDMI.|TV nối máy tính không phát tiếng dù có hình.|Âm thanh qua DisplayPort mất sau khi đổi màn hình.|Thiết bị âm thanh HDMI bị vô hiệu hóa trong danh sách playback.
perf_multiapp|Máy phản hồi chậm khi vừa họp vừa mở bảng tính.|Chuyển giữa trình duyệt và IDE mất vài giây.|Máy giật khi mở nhiều cửa sổ File Explorer.|Máy chậm rõ rệt khi chạy đồng thời máy ảo và trình duyệt.
perf_startup|Desktop mất nhiều phút mới phản hồi sau khi đăng nhập.|Ứng dụng khởi động cùng Windows làm máy chậm lúc đầu.|Task Manager cho thấy nhiều chương trình startup tác động cao.|Máy chạy chậm trong vài phút đầu nhưng sau đó bình thường.
perf_thermal|Xung nhịp CPU giảm khi nhiệt độ tăng trong lúc render.|Quạt chạy tối đa và máy giảm tốc khi chơi game lâu.|Laptop chậm hơn rõ rệt khi đặt ở nơi bí khí.|Máy giảm hiệu năng khi tải kéo dài và nóng lên.
perf_storage|Ổ C chỉ còn vài trăm MB và ứng dụng mở rất chậm.|Windows báo thiếu dung lượng khi tạo tệp tạm.|Máy chậm khi ổ hệ thống gần đầy nhưng không có lỗi cập nhật.|Trình duyệt phản hồi kém khi dung lượng trống ổ C rất thấp.
perf_cpu|Một tiến trình nền dùng gần hết CPU trong nhiều phút.|CPU liên tục ở mức cao khi máy không mở ứng dụng người dùng.|Máy giật khi trình duyệt dùng nhiều tài nguyên CPU.|Tác vụ đơn giản mất nhiều thời gian khi CPU bận xử lý nền.
perf_memory|Máy thường xuyên dùng bộ nhớ ảo khi mở trình duyệt.|RAM tăng dần theo thời gian dù không mở thêm ứng dụng.|Ứng dụng bị đóng do thiếu bộ nhớ trong lúc làm việc.|Chuyển cửa sổ chậm khi Task Manager báo RAM gần hết.
perf_disk|Ổ HDD hoạt động liên tục với thời gian phản hồi cao.|Máy treo ngắn mỗi khi tác vụ nền đọc dữ liệu từ ổ đĩa.|Sao chép tệp nội bộ rất chậm khi disk active time gần tối đa.|Mở ứng dụng mất lâu trong khi CPU thấp nhưng ổ đĩa bận.
perf_background|Tiến trình đồng bộ đám mây làm máy chậm khi sao chép tệp.|Chương trình lập chỉ mục chạy nền chiếm nhiều tài nguyên.|Quét bảo mật định kỳ khiến ứng dụng phản hồi chậm.|Phần mềm nền sử dụng tài nguyên liên tục sau khi đóng cửa sổ.
perf_gpu|Ứng dụng đồ họa chạy chậm vì sử dụng GPU tích hợp thay vì GPU rời.|GPU đạt tải tối đa và tốc độ khung hình thấp.|Bộ nhớ đồ họa gần đầy khi làm việc với mô hình 3D.|Phát video độ phân giải cao bị giật khi GPU giải mã quá tải.
perf_power_plan|CPU giữ xung thấp dù đang chạy tác vụ nặng ở chế độ tiết kiệm pin.|Laptop chậm hơn đáng kể khi chạy bằng pin.|Máy giảm hiệu năng sau khi chuyển sang chế độ tiết kiệm năng lượng.|Ứng dụng xử lý chậm khi giới hạn hiệu năng được bật trong Windows.
update_download|Windows Update tải bản vá đến 20 phần trăm rồi đứng yên.|Bản cập nhật liên tục quay lại trạng thái downloading.|Windows Update báo lỗi tải 0x8024402c.|Bản cập nhật chờ tải dù mạng đang hoạt động bình thường.
update_install|Windows Update báo lỗi cài đặt 0x80073712.|Bản vá tích lũy thất bại với mã 0x80070643.|Windows báo install error 0x80070002 trong Settings.|Bản cập nhật đã tải xong nhưng cài đặt báo lỗi 0x80070005.
update_retry|Cùng một bản vá xuất hiện lại trong danh sách cập nhật sau mỗi lần cài.|Lịch sử cập nhật ghi nhiều lần thất bại cho cùng mã KB.|Windows liên tục yêu cầu thử lại bản cập nhật bảo mật.|Bản cập nhật thất bại mỗi khi nhấn Retry trong Settings.
update_restart|Windows Update vẫn báo restart required sau khi đã khởi động lại.|Máy chờ khởi động lại để hoàn tất bản vá tích lũy.|Thông báo cập nhật yêu cầu lên lịch restart nhưng chưa thực hiện.|Bản cập nhật ở trạng thái pending restart nhiều ngày.
update_error|Windows Update báo 0x800f0922 trong lúc cài bản vá.|Cập nhật tính năng báo 0xC1900101.|Windows Update hiện lỗi 0x80240034.|Bản cập nhật tích lũy báo mã 0x800f0831.
update_storage|Windows Update yêu cầu giải phóng thêm 8 GB trên ổ C.|Bản nâng cấp bị dừng do không đủ dung lượng tạm.|Trình cài đặt bản cập nhật báo lỗi 0x80070070.|Windows Update yêu cầu kết nối thiết bị lưu trữ ngoài để có thêm chỗ trống.
update_service|Windows Update báo dịch vụ cập nhật đang tắt.|Nút Check for updates báo không thể kết nối dịch vụ cập nhật.|Dịch vụ BITS không chạy và bản cập nhật không tải được.|Trang Windows Update báo service registration gặp vấn đề.
update_rollback|Sau khi cài bản vá máy hiện Undoing changes made to your computer.|Windows Update ghi bản cập nhật đã bị hoàn tác sau restart.|Máy quay về phiên bản Windows trước sau khi nâng cấp thất bại.|Thông báo We couldn't complete the updates xuất hiện khi cập nhật.
update_compatibility|Windows Update báo bản nâng cấp chưa sẵn sàng cho thiết bị này.|Trình nâng cấp báo driver không tương thích với phiên bản Windows mới.|Máy không nhận bản cập nhật tính năng do đang bị giữ tương thích.|Trình cài đặt Windows báo ứng dụng cần gỡ trước khi nâng cấp.
update_policy|Windows Update báo Some settings are managed by your organization.|Nút kiểm tra cập nhật bị vô hiệu hóa bởi chính sách quản trị.|Máy báo cập nhật đang bị tạm dừng và không cho tiếp tục.|Windows Update chỉ tìm bản vá từ máy chủ quản lý nội bộ không còn truy cập được.
"""
LABELS = [
    "power",
    "display",
    "stop_error",
    "boot",
    "network",
    "audio",
    "performance",
    "update",
]


def norm(s):
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())


def main():
    path = Path(__file__).resolve().parent.parent / "data" / "symptoms_draft.jsonl"
    rows = [
        json.loads(s)
        for s in path.read_text(encoding="utf-8-sig").splitlines()
        if s.strip()
    ]
    counts = Counter(r["label"] for r in rows)
    if set(counts) != set(LABELS) or any(n not in (10, 50) for n in counts.values()):
        raise SystemExit(
            f"Expected 10 or 50 rows per label; found {counts}. No changes made."
        )
    ids = {r["sample_id"] for r in rows}
    scenarios = {r["scenario_id"] for r in rows}
    texts = {norm(r["text"]) for r in rows}
    next_id = 1
    added = 0
    for line in BANK.strip().splitlines():
        family, *examples = line.split("|")
        label = (
            "stop_error"
            if family.startswith("stop_")
            else "performance" if family.startswith("perf_") else family.split("_")[0]
        )
        for text in examples:
            if counts[label] >= 50 or norm(text) in texts:
                continue
            while f"S{next_id:03d}" in ids or f"SC{next_id:03d}" in scenarios:
                next_id += 1
            sid = f"S{next_id:03d}"
            sc = f"SC{next_id:03d}"
            rows.append(
                dict(
                    sample_id=sid,
                    scenario_id=sc,
                    family_id=family,
                    text=text,
                    label=label,
                    origin="ai_authored_illustration",
                    review_status="pending",
                    reviewer="",
                    review_note="",
                    reference_url="",
                )
            )
            ids.add(sid)
            scenarios.add(sc)
            texts.add(norm(text))
            counts[label] += 1
            added += 1
    if any(counts[k] != 50 for k in LABELS):
        raise SystemExit(
            f"Cannot reach target without duplicates: {counts}. No changes made."
        )
    if added:
        backup = path.with_name("symptoms_backup_80.jsonl")
        if backup.exists():
            raise SystemExit(
                f"Backup already exists: {backup}. Rename it before proceeding; no changes made."
            )
        shutil.copy2(path, backup)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
            encoding="utf-8",
        )
        tmp.replace(path)
    print("ADDED:", added, "TOTAL:", len(rows))
    print("LABELS:", dict(counts))
    print("REVIEW:", dict(Counter(r["review_status"] for r in rows)))
    print(
        "Synthetic draft only; review labels and semantic families before formal evaluation."
    )


if __name__ == "__main__":
    main()
