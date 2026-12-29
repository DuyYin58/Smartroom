# Luma Room — Phòng thông minh bằng Python + PyQt5

Ứng dụng desktop tiếng Việt, chạy mô phỏng trên máy tính. Có điều khiển đèn, máy lạnh, quạt, cảm biến nhiệt độ và mô hình AI dự báo **nhiệt độ ngoài trời trong 6 giờ tới**. Không cần ESP32 hay tài khoản AI. Thời tiết và AI cần Internet.

Giao diện **Midnight** dùng nền xanh đen, màu nhấn xanh ngọc, thẻ thiết bị có màu riêng và công tắc dạng gạt. Hình căn phòng đổi màu đèn theo trạng thái đèn. Ảnh ứng dụng thực tế nằm trong `preview_redesigned.png`.

**Bản thiết kế mới:** bỏ nút Demo; thời tiết tự tải khi khởi động hoặc đổi thành phố. Khi không có Internet, các thiết bị/cảm biến trong phòng vẫn mô phỏng được; ô thời tiết báo chưa kết nối hoặc ghi rõ dữ liệu cũ, không thay bằng số liệu giả.

## 1. Cài đặt và chạy

Dùng **Python 3.11 hoặc 3.12, bản 64-bit**. Trên Windows, giải nén toàn bộ ZIP vào thư mục riêng rồi nhấp đúp `Cai_dat_va_chay.bat`. Lần đầu cần Internet để tải thư viện. Những lần sau không tải lại.

Hoặc mở Terminal tại thư mục chứa `main.py`:

```bash
python -m venv .venv
```

Kích hoạt môi trường trên Windows CMD:

```bat
.venv\Scripts\activate
```

Trên macOS/Linux:

```bash
source .venv/bin/activate
```

Sau đó:

```bash
python -m pip install -r requirements.txt
python main.py
```

Mặc định ứng dụng tải dữ liệu Open-Meteo và huấn luyện AI ở luồng nền. Việc điều khiển thiết bị vẫn hoạt động trong lúc tải. Nếu môi trường ảo cài thư viện chưa xong, kích hoạt lại rồi chạy lại lệnh pip bên trên.

Cửa sổ tự chọn kích thước theo màn hình. Khi cửa sổ hẹp, các thẻ tự xếp dọc; cuộn để xem đủ nội dung. Chiều rộng tối thiểu 1120 pixel.

### Chạy trong VS Code trên Windows

1. Chọn **File → Open Folder** và mở toàn bộ thư mục `SmartRoom_PyQt5`, nơi có `main.py` và `requirements.txt`.
2. Chọn **Terminal → New Terminal**. Nếu Terminal có dấu `>>`, nhấn **Ctrl+C** để về dòng nhập lệnh.
3. Tạo môi trường và cài thư viện:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

4. Để nút ▶ dùng đúng môi trường đã cài: nhấn **Ctrl+Shift+P → Python: Select Interpreter**, chọn `.venv\Scripts\python.exe` trong thư mục dự án. Sau đó mở `main.py` và bấm ▶.

Các lệnh dùng trực tiếp Python trong `.venv`, nên không cần đổi chính sách chạy PowerShell.

Gói phụ thuộc cố định PyQt5 5.15.11 và Qt 5.15.2 là bộ đã chạy kiểm thử trong môi trường Linux. Khi báo thiếu thư viện đồ họa Qt/xcb trên Linux, cài các thư viện hệ thống của Qt5; Windows dùng runtime đi kèm wheel. Gói này hướng tới Windows x64/Linux x64; chưa kiểm thử trực tiếp trên Windows và macOS.

## 2. Thao tác sử dụng

| Thành phần | Cách dùng / hành vi |
|---|---|
| Đèn | Bật/tắt và đổi độ sáng 10–100%. |
| Máy lạnh | Bật/tắt; đặt 16–30°C. Bộ điều nhiệt giả lập có dải trễ quanh nhiệt độ đặt. |
| Quạt | Bật/tắt; 3 tốc độ. Quạt tăng trao đổi khí, không tự tạo hơi lạnh. |
| Nhiệt độ phòng | Cảm biến DHT22 **mô phỏng**, cập nhật 2 giây/lần; độ ẩm cũng giả lập. |
| Thanh Thử nhiệt độ | Kéo để đặt tức thời nhiệt độ phòng 15–40°C. Chọn Tạm dừng để giữ giá trị khi trình diễn. |
| Tự động | Máy lạnh bật khi ≥29°C, tắt khi ≤27°C; quạt bật khi ≥27°C, tắt khi ≤26°C. Trong khoảng giữa giữ trạng thái cũ. |
| Điều khiển công tắc thủ công | Tắt chế độ tự động để thao tác của người dùng được giữ lại. |
| Về nhà | Bật đèn 80%, máy lạnh 26°C, quạt mức 1. |
| Đi ngủ | Tắt đèn, máy lạnh 27°C, quạt mức 1. |
| Ra ngoài | Tắt tất cả thiết bị và chế độ tự động. |
| Thành phố | Đổi thành phố để tự tải dữ liệu trực tuyến. Có 5 thành phố Việt Nam. |
| Cập nhật thời tiết | Tải Open-Meteo qua HTTPS; huấn luyện AI trên dữ liệu vừa tải. Trong 60 giây sau khi tải thành công, dùng lại bản vừa tải của thành phố đó. |
| Nhật ký | Ghi thao tác, kết quả tải dữ liệu và lỗi. Giữ tối đa 80 dòng. |

Nên thử theo thứ tự: bật/tắt từng thiết bị → chọn Tự động → chọn Tạm dừng → kéo nhiệt độ lên 31°C và xuống 25°C → chọn các kịch bản → thử thời tiết trực tuyến.

**Tạm dừng** chỉ dừng mô hình nhiệt độ/độ ẩm, vẫn cho phép kéo thanh nhiệt độ và điều khiển thiết bị. Chế độ tự động áp dụng theo giá trị cảm biến đang giữ; điện năng ước tính vẫn tích lũy theo thời gian.

## 3. Dữ liệu thời tiết và AI

Luồng xử lý: `Open-Meteo → 45 ngày nhiệt độ theo giờ → đặc trưng 24 giờ trước → RandomForestRegressor → 6 nhiệt độ của 6 giờ kế tiếp`.

- **Đầu vào:** 24 nhiệt độ gần nhất, trung bình và độ lệch chuẩn 6 giờ, biến thiên 1 giờ, sin/cos của giờ dự báo.
- **Mô hình:** Random Forest 90 cây, nhiều đầu ra; dự báo trực tiếp cả 6 giờ. Không dùng chatbot, không cần API key AI.
- **Kiểm thử:** 80% đầu chuỗi để học, 20% cuối chuỗi để kiểm thử, không xáo trộn; bỏ 5 mẫu ở ranh giới để nhãn 6 giờ không chồng giữa hai tập. Sau đánh giá, huấn luyện lại bằng toàn bộ dữ liệu quá khứ để dự báo mới.
- **MAE:** sai số tuyệt đối trung bình của cả 6 giờ, tính trên phần kiểm thử. Hiển thị thêm mốc so sánh “giữ nguyên nhiệt độ gần nhất”. Sai số được tính mỗi lần chạy, không đặt cố định. Các cửa sổ kiểm thử chồng lấn nên không phải các mẫu hoàn toàn độc lập.
- **Đường xanh:** AI tự tính. **Đường vàng nét đứt:** dự báo Open-Meteo. Chuỗi tham chiếu tương lai không được đưa vào huấn luyện hoặc làm đặc trưng AI.
- **Dữ liệu kiểm thử:** hàm `make_demo()` chỉ tạo dữ liệu tổng hợp cho các bài kiểm thử tự động. Giao diện sử dụng dữ liệu trực tuyến; không có nút hoặc đường chuyển sang thời tiết giả.
- **Chế độ trực tuyến:** nhiệt độ/độ ẩm/gió hiện tại và xác suất mưa lấy từ Open-Meteo. Dữ liệu quá khứ lấy qua `past_days=45`. Đây là đầu ra mô hình khí tượng/chuỗi dự báo lưu trữ, không phải cảm biến phòng hoặc số đo trạm khí tượng độc lập. MAE của AI được tính đối với chuỗi đó, không chứng minh tốt hơn dịch vụ khí tượng.
- AI trong dự án dự báo **nhiệt độ**. Xác suất mưa và mô tả trời mây/mưa do API cung cấp. Gợi ý làm mát và chế độ tự động dùng **quy tắc ngưỡng**, tách khỏi mô hình học máy.
- Không có Internet hoặc API lỗi: giữ nguyên dữ liệu đã tải và ghi “DỮ LIỆU CŨ”; nếu chưa tải lần nào, để trống các chỉ số và báo chưa có dữ liệu. Có thể bấm Cập nhật thời tiết để thử lại.

Mô hình đơn giản nhằm minh họa học máy cho đồ án; 45 ngày một vị trí không đủ để đại diện mọi mùa, vùng hoặc hiện tượng thời tiết cực đoan.

## 4. Sửa trong Qt Designer

Mở `ui/smart_room.ui` bằng **Qt Designer dành cho Qt5**, sửa nội dung/kích thước/bố cục rồi lưu. Chạy lại `python main.py`; `uic.loadUi()` nạp trực tiếp tệp này nên không cần chuyển đổi thủ công.

Giữ nguyên `objectName` của các nút, nhãn và ô nhập vì Python dùng các tên này để kết nối sự kiện. Công tắc `ToggleSwitch` được promote từ `QPushButton`, định nghĩa trong `widgets.py`; Qt Designer hiển thị phần này dưới dạng nút cơ sở. Đồ thị và hình vector được gắn vào những vùng trống sau khi ứng dụng chạy. Màu và kiểu dáng nằm trong `style.qss`, được nhúng vào `.ui` để xem nền tối trong Designer và áp dụng lại khi chạy.

Qt Designer là công cụ chỉnh sửa tùy chọn; không cần cài để chạy ứng dụng. Có thể cài qua bộ Qt5 chính thức. Không cài PySide6 để chạy dự án này.

## 5. Tệp chương trình

| Tệp | Vai trò |
|---|---|
| `main.py` | Nạp `.ui`, kết nối tín hiệu/slot, cập nhật thiết bị, luồng nền và xử lý lỗi. |
| `room.py` | Trạng thái thiết bị, bộ điều nhiệt, mô phỏng nhiệt độ và điện năng. |
| `weather_ai.py` | Gọi API, kiểm tra dữ liệu, tạo mẫu kiểm thử, huấn luyện và kiểm thử AI. |
| `widgets.py` | Công tắc dạng gạt, đồ thị và hình vector bằng QPainter/QSvgRenderer. |
| `style.qss` | Màu sắc, phông chữ, các nút và thẻ. |
| `ui/smart_room.ui` | Bố cục mở được trong Qt Designer. |
| `assets/` | Mũi tên vector cho ô chọn/nhập. |
| `tests/test_system.py` | Kiểm thử thiết bị, trễ ngưỡng, dữ liệu thiếu, mất mạng, đổi thành phố và tránh dùng tương lai cho AI. |

Để nối phần cứng sau này: thay các thao tác trong `toggle_device()` bằng lệnh MQTT/Serial đến ESP32; thay cập nhật cảm biến giả lập bằng dữ liệu DHT22. Bản bàn giao hiện tại chưa kết nối phần cứng và chưa cấu hình MQTT.

Công suất giả định: LED tối đa 12W, máy nén 850W/đợi 20W, quạt 25/35/45W. Điện năng lấy công suất tích phân theo thời gian thực của phiên chạy. Các con số chỉ phục vụ mô phỏng.

## 6. Kiểm thử

```bash
python -m unittest discover -s tests -v
```

Kiểm tra giao diện không cần màn hình trên Linux:

```bash
QT_QPA_PLATFORM=offscreen python main.py --screenshot preview.png
```

Nguồn kỹ thuật và ghi công:

- [Open-Meteo Weather Forecast API](https://open-meteo.com/en/docs), [điều khoản API](https://open-meteo.com/en/terms), dữ liệu theo CC BY 4.0; endpoint miễn phí phục vụ học tập/phi thương mại theo giới hạn dịch vụ.
- [RandomForestRegressor](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestRegressor.html).
- [Đặc trưng trễ và đánh giá chuỗi thời gian](https://scikit-learn.org/stable/auto_examples/applications/plot_time_series_lagged_features.html).
- [PyQt5](https://pypi.org/project/PyQt5/). Lưu ý giấy phép PyQt5 (GPL/commercial) nếu phân phối ứng dụng thương mại.
