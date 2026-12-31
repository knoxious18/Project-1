# Bàn cờ và luật

Trạng thái: đã chơi được

Người dùng làm được: đi quân bằng click hoặc kéo thả, thấy nước hợp lệ, phong cấp, đi lại, xoay bàn, nạp và chép FEN, nhập xuất PGN. Hai người chơi trên cùng một máy, chọn thời gian trước khi vào ván, có cộng giờ. Từ một ván, kể cả ván dán vào bằng PGN, bấm "Phân tích ván này" để mở ở [[phan-tich]].

Code hiện tại: `src/chess/board_manager.py`, `src/chess/board_widget.py`, `src/chess/promotion_dialog.py`, `src/feature/offline_play/session.py`, `src/feature/offline_play/time_control.py`, `src/feature/offline_play/move_table.py`

Đã chốt:
- Luật nằm trong `BoardManager`, giao diện không tự sửa bàn cờ
- Hòa lặp 3 lần và luật 50 nước chỉ tính sau khi nước đó đã đi, xem [[luat-hoa]]
- Hết giờ cũng do `BoardManager` kết luận thắng, thua hay hòa, xem [[dong-ho-va-di-lai]]
- Quân đã ăn tính bằng cách đi lại ván từ đầu, nên đi lại hay nạp PGN đều đúng, và tính cả bắt tốt qua đường
- Lịch sử là một danh sách thẳng (`MoveRecord`), đủ cho ván 1v1 và ván AI. Cây nước có nhánh nằm riêng ở [[phan-tich]]

Còn lại:
- Lưu ván ra đĩa (hiện chỉ xem PGN trên hộp thoại)

Bản viết dài: `Lưu trữ/EXP1.md`
