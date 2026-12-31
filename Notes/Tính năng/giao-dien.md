# Giao diện

Trạng thái: đã chơi được

Người dùng làm được: lúc mở app thấy tên REALCHESS và ba nút có chữ Play, Analysis, Đồ thị. Play mở tiếp Online, 2 người và Bot, mỗi nút có chữ. Bot chọn quân, thời gian, đi lại và Elo trên cùng màn hình. Tên mức (Beginner, Intermediate, ...) đứng cạnh số Elo, thanh kéo có vạch từng mức. Vào 2 người hoặc bot là một ván mới. Analysis giữ màn cũ. Sáng và tối dùng cùng một bảng màu: nền giấy ấm hoặc xanh đêm, nút xanh ngọc, điểm nhấn vàng. Bàn vẫn chọn được bốn màu ô. Ô đang chọn, nước vừa đi, nước hợp lệ, vua bị chiếu và mũi tên dùng màu trạng thái riêng. Giữ quân bằng chuột trái rồi bấm chuột phải thì quân về ô cũ, không vẽ mũi tên.

Code hiện tại: `src/app/intro_widget.py`, `src/chess/themes.py`, `src/feature/settings/theme/settings_dialog.py`, `src/chess/board_widget.py`, `src/data/settings.py`

Đã chốt:
- Màu bàn, kiểu quân và tốc độ animation lưu trong `settings.json`
- Sáng và tối lấy token trong [[mau-giao-dien]]. Bốn màu ô bàn giữ nguyên. Màu trạng thái trên bàn dùng chung
- Animation dùng cho click-to-move và nước của AI. Kéo thả thì đặt quân ngay
- Mũi tên vẽ thành một đa giác để màu trong suốt không bị đậm ở chỗ nối
- Màn đầu ghi REALCHESS và tên từng mục. Vào một kiểu chơi thì bàn được xếp lại từ đầu. Online và đồ thị hiện nhưng chưa vào được

Còn lại:
- Đồng hồ khi hai người chơi với nhau, và cộng giờ
- Online
- Đồ thị khai cuộc

Bản viết dài: `Lưu trữ/EXP2.md`
