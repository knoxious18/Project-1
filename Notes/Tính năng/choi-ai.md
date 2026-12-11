# Chơi với AI

Trạng thái: đang làm

Người dùng làm được: từ intro chọn chơi với AI, chọn trắng, đen hoặc ngẫu nhiên, chọn một trong 25 mức Elo (Beginner 250 đến Maximum 3200). Đến lượt máy thì quân người bị khóa, Stockfish nghĩ trên luồng nền, rồi bàn animate nước đi. Đi lại, ván mới, hoặc về trang chủ thì hủy nước máy đang tính.

Code hiện tại: `src/engine/difficulty.py`, `src/engine/engine_manager.py`, `src/engine/worker.py`, `src/ui/ai_setup_dialog.py`, phần chế độ AI trong `src/ui/main_window.py`

Đã chốt:
- Gọi file thực thi Stockfish qua UCI, xem [[engine-uci]]
- 1400–2900 dùng `UCI_Elo`. Maximum tắt giới hạn sức mạnh. 250–1300 do app tự chọn nước yếu, xem [[elo-duoi-1320]]
- `ai_move_diversity` đã có trong `settings.json` nhưng chưa được dùng

Còn lại:
- Phong cách chơi khác nhau
- Đồng hồ, gợi ý
- Tách controller AI khỏi `MainWindow` khi chuyển sang cây thư mục ở [[kien-truc]]

Bản viết dài về bàn cờ dùng chung: `Lưu trữ/EXP1.md`
