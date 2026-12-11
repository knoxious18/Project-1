# Engine: file Stockfish và giao thức UCI

Ngày: 11/12/2026, rút từ cách code đang chạy và từ `Tham khảo/Tham khảo 1 từ Claude.md`

## Đã chọn

App gọi file `stockfish-windows-x86-64-universal.exe` qua UCI, bằng `python-chess` (`SimpleEngine`). Không biên dịch mã C++ trong thư mục `stockfish/` vào chương trình Python.

Độ khó từ 1400 đến 2900 dùng `UCI_LimitStrength` và `UCI_Elo`. Cách chơi yếu hơn 1320, và nhãn Maximum, nằm ở [[elo-duoi-1320]].

## Vì sao

Stockfish đã là một tiến trình riêng. Nhúng mã nguồn vào app không giúp luật cờ hay giao diện. Phân tích offline cũng gọi cùng một tiến trình, nên [[choi-ai]] và [[phan-tich]] dùng chung `EngineManager`.

Tìm nước chạy trên `QThread` để cửa sổ không đơ. Mỗi yêu cầu có `request_id`. Kết quả về trễ sau khi người dùng đi lại hoặc về trang chủ thì bỏ.

Phong cách “thích ăn quân” hay “thích tấn công” vẫn chưa làm. `RatedPlayStyle` hiện chỉ dùng để hạ mức dưới 1320, bằng cách xin nhiều nước rồi chọn nước kém hơn.

Giấy phép Stockfish là GPLv3. Nếu phát hành kèm file engine thì phải giữ giấy phép và phần mã nguồn Stockfish tương ứng. Thư mục `stockfish/` trong repo đang chứa cả mã upstream lẫn file exe. App chỉ cần file exe để chạy.
