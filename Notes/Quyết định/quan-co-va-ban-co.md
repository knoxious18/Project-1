# Quân cờ và cách vẽ bàn

Ngày: 01/01/2027

Trước:

![[giao-dien-truoc.png|529]]

Sau:

![[giao-dien-sau.png|529]]

## Đã chọn

- Quân cờ là file SVG có sẵn trong `assets/pieces/`, không tự vẽ bằng code nữa. Mặc định là bộ Staunton (`staunty`).
- Mỗi quân được vẽ ra ảnh một lần, rồi dán lại ở mọi lần vẽ bàn.
- Bàn cờ không còn lề. Cạnh ô luôn là số nguyên.
- Tên người chơi, quân đã ăn và đồng hồ nằm sát trên và dưới bàn, cùng bề rộng với bàn.

## Vì sao không tự vẽ quân

Bộ cũ ghép từ hình tròn, chữ nhật và vài đường cong. Mã và hậu là hình khó, ghép kiểu đó nhìn thô. Vẽ một bộ quân đẹp là việc của người vẽ, không phải phần đáng kể của dự án này.

Bộ quân của chess.com có bản quyền riêng nên không lấy. Lichess là mã nguồn mở và ghi rõ giấy phép của từng bộ. Đã so 15 bộ trên cùng một bàn xanh, rồi giữ bốn bộ khác hẳn nhau. Tác giả và giấy phép ghi trong `assets/README.md`. Hai bộ `staunty` và `maestro` cấm dùng để bán.

Học từ chess.com là cách bày: màu ô, màu vàng cho nước vừa đi, chấm mờ cho nước đi được, thanh người chơi trên dưới bàn, một cột bên phải.

## Quân chạy bị giật

| Thấy gì | Vì sao | Sửa thế nào |
|---|---|---|
| Đổi sang quân mới thì vẽ một lần bàn cờ mất 9 ms, bộ Maestro 19 ms | SVG là lệnh vẽ, không phải ảnh. Mỗi lần vẽ bàn, Qt đọc lại lệnh và tô lại cả 32 quân. Hình càng đẹp càng nhiều lệnh | `_prepare_pictures` vẽ 12 loại quân ra ảnh, lần sau chỉ dán. Còn 2 ms với mọi bộ |

Màn hình 60 Hz đổi hình 16,7 ms một lần. Vẽ một bàn mất 19 ms thì không kịp, nên quân đang chạy sẽ khựng.

Ảnh phải vẽ lại khi đổi bộ quân, khi ô bàn đổi cỡ, hoặc khi kéo cửa sổ sang màn hình có độ phóng to khác. Ba thứ đó gộp thành một khóa (`_pictures_key`). Khóa đổi thì vẽ lại, không đổi thì dùng tiếp.

## Hai chi tiết nhỏ

- **Cạnh ô là số nguyên.** Bàn rộng 650 điểm chia 8 ra 81,25. Mép ô rơi vào giữa hai điểm ảnh thì hiện một vệt mờ giữa các ô. Chia lấy phần nguyên thì hết.
- **Ảnh vẽ to hơn cỡ hiển thị.** Windows để 125% thì một điểm của Qt là 1,25 điểm thật trên màn hình. Vẽ đúng cỡ rồi phóng lên thì nhòe, nên ảnh được vẽ theo `devicePixelRatio`.

## Chỗ trong code

- `src/chess/pieces.py` — danh sách bộ quân, đọc file, vẽ ra ảnh
- `src/chess/board_widget.py` — `paintEvent` gọi lần lượt: ô, tọa độ, nước đi được, quân, mũi tên
- `src/app/board_area.py` — xếp bàn và hai thanh người chơi, đổi chỗ khi xoay bàn
- `src/feature/offline_play/player_bar.py` — một thanh người chơi
- `src/chess/board_manager.py` — `get_captured` đi lại ván từ đầu để biết quân nào đã bị ăn, `get_material_lead` tính chênh lệch điểm quân
- `tests/test_look.py`
