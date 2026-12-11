# Giao diện

Trạng thái: đã chơi được

Người dùng làm được: intro với ba chế độ (người, AI, phân tích), sáng/tối, bốn màu bàn, ba kiểu quân (cổ điển, tối giản, ấm áp), bốn tốc độ animation, mũi tên thẳng và mũi tên chữ L, highlight ô. Giữ quân bằng chuột trái rồi bấm chuột phải thì quân về ô cũ, không vẽ mũi tên.

Code hiện tại: `src/ui/intro_widget.py`, `src/ui/themes.py`, `src/ui/settings_dialog.py`, `src/ui/board_widget.py`, `src/core/settings.py`

Đã chốt:
- Màu bàn, kiểu quân và tốc độ animation lưu trong `settings.json`
- Animation dùng cho click-to-move và nước của AI. Kéo thả thì đặt quân ngay
- Mũi tên vẽ thành một đa giác để màu trong suốt không bị đậm ở chỗ nối

Còn lại:
- Đồng hồ trên bàn
- Phân tích từ intro mới hiện thông báo “làm sau”, xem [[phan-tich]]

Bản viết dài: `Lưu trữ/EXP2.md`
