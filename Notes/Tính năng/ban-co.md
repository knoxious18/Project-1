# Bàn cờ và luật

Trạng thái: đã chơi được

Người dùng làm được: đi quân bằng click hoặc kéo thả, thấy nước hợp lệ, phong cấp, đi lại, xoay bàn, nạp và chép FEN, nhập xuất PGN. Hai người chơi trên cùng một máy.

Code hiện tại: `src/chess/board_manager.py`, `src/chess/board_widget.py`, `src/chess/promotion_dialog.py`, `src/feature/offline_play/session.py`

Đã chốt:
- Luật nằm trong `BoardManager`, giao diện không tự sửa bàn cờ
- Hòa lặp 3 lần và luật 50 nước chỉ tính sau khi nước đó đã đi, xem [[luat-hoa]]
- Lịch sử hiện là một danh sách thẳng (`MoveRecord`). Đủ cho ván 1v1 và ván AI

Còn lại:
- Đồng hồ và cộng giờ
- Lưu ván ra đĩa (hiện chỉ xem PGN trên hộp thoại)
- Cây nước có nhánh, khi làm [[phan-tich]] và [[khai-cuoc]]

Bản viết dài: `Lưu trữ/EXP1.md`
