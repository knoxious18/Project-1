# Giao diện

Trạng thái: đã chơi được

Người dùng làm được: mở app thấy bàn cờ bên trái và cột chọn bên phải: Chơi, Phân tích, Đồ thị khai cuộc. Chơi mở tiếp Bot, 2 người và Online. Trang 2 người chọn thời gian. Trang Bot chọn quân, thời gian, sức cờ và đi lại; chọn quân đen thì bàn bên trái xoay theo. Trong ván, hai thanh trên và dưới bàn có tên, quân đã ăn, điểm chênh lệch và đồng hồ. Cột phải có lượt đi, bảng nước và các nút. Tốt tới hàng cuối thì bốn quân hiện ngay trên ô đó; bấm ra ngoài là hủy nước. Cài đặt đổi được sáng tối, bốn màu bàn, bốn bộ quân và tốc độ quân chạy, thấy ngay khi chọn; Hủy, Esc hoặc nút X đều trả về như cũ. Giữ quân bằng chuột trái rồi bấm chuột phải thì quân về ô cũ, không vẽ mũi tên.

![[giao-dien-chon-bot.png|529]]

Code hiện tại: `src/app/intro_widget.py`, `src/app/board_area.py`, `src/chess/board_widget.py`, `src/chess/pieces.py`, `src/chess/icons.py`, `src/chess/themes.py`, `src/chess/promotion_dialog.py`, `src/feature/settings/theme/settings_dialog.py`, `src/data/settings.py`

Đã chốt:
- Quân cờ là file SVG có giấy phép mở, xem [[quan-co-va-ban-co]]
- Màu của cả app nằm trong một bảng, xem [[mau-giao-dien]]
- Màu bàn, kiểu quân và tốc độ quân chạy lưu trong `settings.json`. Tên kiểu quân của bản cũ không còn thì app dùng bộ mặc định
- `main.py` dùng kiểu Fusion của Qt để app trông giống nhau trên mọi bản Windows
- Quân chạy khi bấm hai ô và khi AI đi. Kéo thả thì đặt quân ngay
- Mũi tên vẽ thành một đa giác để màu trong suốt không bị đậm ở chỗ nối
- Vào một kiểu chơi thì bàn được xếp lại từ đầu. Online và đồ thị hiện nhưng chưa vào được

Còn lại:
- Online
- Đồ thị khai cuộc
- Bấm vào một nước trong bảng để xem lại thế cũ ngay trong ván (hiện phải sang phân tích)

Bản viết dài: `Lưu trữ/EXP2.md`
