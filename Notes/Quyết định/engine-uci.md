# Engine: file Stockfish và giao thức UCI

Ngày: 11/12/2026, rút từ cách code đang chạy và từ `Tham khảo/Tham khảo 1 từ Claude.md`

## Đã chọn

App gọi file `stockfish-windows-x86-64-universal.exe` qua UCI, bằng `python-chess` (`SimpleEngine`). Không biên dịch mã C++ trong thư mục `stockfish/` vào chương trình Python.

Độ khó từ 1400 đến 2900 dùng `UCI_LimitStrength` và `UCI_Elo`. Cách chơi yếu hơn 1320, và nhãn Maximum, nằm ở [[elo-duoi-1320]].

## Vì sao

Stockfish đã là một tiến trình riêng. Nhúng mã nguồn vào app không giúp luật cờ hay giao diện. Phân tích offline cũng gọi cùng một tiến trình, nên [[choi-ai]] và [[phan-tich]] dùng chung `EngineManager`.

Tìm nước chạy trên `QThread` để cửa sổ không đơ. Mỗi yêu cầu có `request_id`. Kết quả về trễ sau khi người dùng đi lại hoặc về trang chủ thì bỏ.

## Yêu cầu cũ còn xếp hàng

Ngày: 31/12/2026

Luồng nền làm lần lượt từng yêu cầu. Khi phân tích, bấm mũi tên ba lần thì có ba thế xếp hàng. Lệnh hủy chỉ dừng được lần tìm đang chạy. Hai thế còn lại vẫn chạy đủ 5 giây mỗi thế, và kết quả của thế giữa bị bỏ vì `request_id` đã cũ. Người dùng thấy các hướng đi trống hơn 5 giây.

Cách sửa: `EngineService` nhớ số của yêu cầu mới nhất (`wanted_request`). Tới lượt một yêu cầu mà số không khớp thì bỏ qua, không hỏi Stockfish. Hủy thì xóa số đó, nên mọi thứ đang xếp hàng đều bị bỏ.

Còn một khe nhỏ: lần đầu mở Stockfish mất một lúc, và lệnh hủy trong lúc đó bị xóa mất. Giờ cờ hủy được đặt lại trước khi mở Stockfish, không phải sau.

Vậy có hai lớp, mỗi lớp một việc. `wanted_request` để không phí thời gian tìm. `request_id` ở `PlaySession` và `AnalysisSession` để không dùng nhầm kết quả về trễ.

Đo trên máy mình, bấm nhanh ba lần: từ 5,4 giây xuống 0,4 giây. Test: `tests/test_engine_queue.py`.

Chấm cả ván là một yêu cầu dài, hỏi Stockfish hàng chục thế liền nhau. Nó xem lại `wanted_request` trước mỗi thế, nên lệnh hủy có hiệu lực sau nhiều nhất một thế (0,3 giây). Xem [[cham-diem-van]].

## Còn lại và giấy phép

Phong cách “thích ăn quân” hay “thích tấn công” vẫn chưa làm. `RatedPlayStyle` hiện chỉ dùng để hạ mức dưới 1320, bằng cách xin nhiều nước rồi chọn nước kém hơn.

Giấy phép Stockfish là GPLv3. Nếu phát hành kèm file engine thì phải giữ giấy phép và phần mã nguồn Stockfish tương ứng. Thư mục `stockfish/` chỉ nằm trên máy, Git bỏ qua cả thư mục. App chỉ cần file exe để chạy, cách tải ghi trong `README.md`.
