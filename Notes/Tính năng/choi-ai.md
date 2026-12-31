# Chơi với AI

Trạng thái: đã chơi được

Người dùng làm được: vào Chơi rồi Bot, trên cùng một trang chọn trắng, đen hoặc ngẫu nhiên, thời gian (không giới hạn, 1, 3|2, 5, 10, 15|10), bật hoặc tắt đi lại, và một trong 25 mức Elo. Đến lượt máy thì quân người bị khóa, Stockfish nghĩ trên luồng nền, cạnh tên bot hiện "đang nghĩ…", rồi quân chạy tới ô mới. Đi lại thì về nước gần nhất của mình. Đi lại, ván mới, hoặc về trang chủ thì hủy nước máy đang tính. Hết giờ thì ván dừng và ghi rõ ai thắng. Nạp một thế tới lượt bot thì bot đi ngay.

Code hiện tại: `src/app/intro_widget.py`, `src/feature/offline_play/ai/difficulty.py`, `src/feature/offline_play/ai/engine_manager.py`, `src/feature/offline_play/ai/worker.py`, `src/feature/offline_play/session.py`

Đã chốt:
- Gọi file thực thi Stockfish qua UCI, xem [[engine-uci]]
- 1400–2900 dùng `UCI_Elo`. Maximum tắt giới hạn sức mạnh. 250–1300 do app tự chọn nước yếu, xem [[elo-duoi-1320]]
- `ai_move_diversity` đã có trong `settings.json` nhưng chưa được dùng
- Hết giờ, đi lại và rời ván: xem [[dong-ho-va-di-lai]]
- Controller AI nằm trong `PlaySession`, cùng cây với [[kien-truc]]

Còn lại:
- Phong cách chơi khác nhau
- Gợi ý
- Bot chưa nhìn đồng hồ, mỗi nước nghĩ một khoảng cố định

Bản viết dài về bàn cờ dùng chung: `Lưu trữ/EXP1.md`
