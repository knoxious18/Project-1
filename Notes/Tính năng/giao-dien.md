# Giao diện

Trạng thái: đã chơi được

Người dùng làm được: intro với ba chế độ (người, AI, phân tích), sáng/tối, bốn màu bàn, ba kiểu quân (cổ điển, tối giản, ấm áp), bốn tốc độ animation, mũi tên thẳng và mũi tên chữ L, highlight ô. Giữ quân bằng chuột trái rồi bấm chuột phải thì quân về ô cũ, không vẽ mũi tên.

Code hiện tại: `src/app/intro_widget.py`, `src/chess/themes.py`, `src/feature/settings/theme/settings_dialog.py`, `src/chess/board_widget.py`, `src/data/settings.py`

Đã chốt:
- Màu bàn, kiểu quân và tốc độ animation lưu trong `settings.json`
- Animation dùng cho click-to-move và nước của AI. Kéo thả thì đặt quân ngay
- Mũi tên vẽ thành một đa giác để màu trong suốt không bị đậm ở chỗ nối

Còn lại:
- Đồng hồ trên bàn

Bản viết dài: `Lưu trữ/EXP2.md`
