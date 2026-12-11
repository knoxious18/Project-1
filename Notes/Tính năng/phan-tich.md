# Phân tích ván

Trạng thái: đang làm

Người dùng làm được: từ intro mở Phân tích, đặt quân trên bàn (bấm hoặc kéo từ khay), thấy quân đang chọn, chọn lượt đi và quyền nhập thành, sửa FEN, rồi tải. Trong lúc phân tích vẫn đi được quân trên bàn. Stockfish hiện 3 hướng đi. Bấm một nước trong hướng đi thì bàn nhảy tới thế đó và dòng nước đã đi hiện bên dưới. Nút mũi tên đi tới lui trên hướng đang chọn.

Code hiện tại: `src/ui/analysis_panel.py`, `src/engine/lines.py`, `src/engine/engine_manager.py`, `src/ui/board_widget.py`

Đã chốt:
- Dùng cùng file Stockfish với [[choi-ai]], nhưng phân tích ở sức mạnh đầy đủ, xem [[phan-tich-suc-manh]]
- Dựng thế cờ xong mới chạy line. Thế không hợp lệ thì không gửi cho engine
- Khay quân kéo thả được. Nút tẩy, xóa bàn, xoay, về thế ban đầu là icon
- Phân tích không khóa bàn. Nước tự đi hoặc nước bấm trong line được ghi từ thế gốc

Còn lại:
- Accuracy
- Phân loại nước: best, excellent, good, inaccuracy, mistake, blunder, miss
- Đồ thị đánh giá
- Tab Ván đấu và Khai cuộc mới là chỗ trống

![[Pasted image 20261125004351.png|529]]

Công thức accuracy và nhãn nước của Lichess nằm trong `Tham khảo/Tham khảo 1 từ Claude.md`. Chưa chọn công thức cho RealChess.
