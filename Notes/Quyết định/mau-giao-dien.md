# Bảng màu sáng và tối

Ngày: 12/12/2026

## Đã chọn

Cả app đọc một bảng token, không tự đặt màu lục xám ở từng màn.

| Việc | Sáng | Tối |
|---|---|---|
| Nền | #F5F3EC | #0E1928 |
| Mặt thẻ | #FFFFFF | #17283B |
| Mặt nổi | #F0EEE7 | #20364B |
| Chữ chính | #14263D | #F3F0E8 |
| Chữ phụ | #526B7A | #AAB8C6 |
| Nút chính | #087F75 | #18A999 |
| Chữ trên nút chính | #FFFFFF | #14263D |
| Nhấn vàng | #9A752F | #D6A84F |
| Viền | #DCE3E8 | #2D4054 |

Chữ lớn trên màn đầu là 36px, đậm. Chữ nút là 14px, đậm vừa. Khoảng cách lấy bội của 4px.

Bốn màu ô bàn (xanh, gỗ, biển, đá) vẫn để người dùng chọn. Màu trạng thái thì dùng chung, phủ lên ô với độ trong:

- Ô đang chọn: #2CBFAE
- Nước vừa đi: #E5C76B
- Nước đi được: #267C59
- Vua bị chiếu: #D96C5F
- Ô người tô và mũi tên xem trước: #5A9BCB cho ô, #D6A84F cho mũi tên

Nước tốt nhất của engine và gợi ý bài học chưa có chỗ vẽ riêng. Màu đã nằm trong bảng để lúc làm thì dùng, không chọn lại.

## Vì sao

Màu cũ là lục xám trên nền gần trắng, tối thì là xám than. Sáng và tối không cùng một họ. Bảng mới lấy giấy ấm với chữ xanh đậm khi sáng, và xanh đêm với chữ kem khi tối. Nút bấm là xanh ngọc, điểm nhấn là vàng, nên mắt tách được việc chính với việc phụ.

## Chú ý khi viết màu và nút

- Màu trong suốt của Qt viết độ trong trước: `#AARRGGBB`. Web viết sau: `#RRGGBBAA`. Viết nhầm kiểu web thì Qt không báo lỗi mà ra màu khác. Nước đang đứng trong bảng phân tích từng gần như không thấy vì lỗi này. Dùng hàm `faded` trong `themes.py`, không tự nối chuỗi.
- Nút toàn app có lề ngang 16px. Nút chỉ có một ký hiệu, rộng 40px, thì còn 8px cho hình và bị cắt. Các nút đó phải đặt `padding: 0`.

## Chỗ trong code

- `src/chess/themes.py` — token, stylesheet cửa sổ và hộp thoại, màu trạng thái bàn
- `src/app/intro_widget.py`, `src/app/main_window.py` — màn đầu và khung app
- `src/chess/board_widget.py` — ô chọn, nước vừa đi, nước hợp lệ, chiếu, mũi tên
- `src/feature/analysis/panel.py`, `src/feature/offline_play/session.py` — cột phân tích và cột ván đấu đổi theo sáng tối
