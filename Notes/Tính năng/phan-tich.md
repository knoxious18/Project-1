# Phân tích ván

Trạng thái: đang làm

Người dùng làm được: từ intro mở Phân tích, đặt quân trên bàn, chọn lượt đi và quyền nhập thành, sửa FEN, rồi tải. Stockfish hiện 3 hướng đi kèm điểm và chuỗi nước. Nút mũi tên đi tới lui trên hướng đang chọn.

Code hiện tại: `src/ui/analysis_panel.py`, `src/engine/lines.py`, `src/engine/engine_manager.py`, `src/ui/board_widget.py`

Đã chốt:
- Dùng cùng file Stockfish với [[choi-ai]], nhưng phân tích ở sức mạnh đầy đủ, xem [[phan-tich-suc-manh]]
- Dựng thế cờ xong mới chạy line. Thế không hợp lệ thì không gửi cho engine

Còn lại:
- Accuracy
- Phân loại nước: best, excellent, good, inaccuracy, mistake, blunder, miss
- Đồ thị đánh giá
- Tab Ván đấu và Khai cuộc mới là chỗ trống

![[Pasted image 20261125004351.png|529]]

Công thức accuracy và nhãn nước của Lichess nằm trong `Tham khảo/Tham khảo 1 từ Claude.md`. Chưa chọn công thức cho RealChess.
