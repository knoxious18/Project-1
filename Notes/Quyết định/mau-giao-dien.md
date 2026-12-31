# Bảng màu sáng và tối

Ngày: 12/12/2026. Đổi màu: 01/01/2027

## Đã chọn

Cả app đọc một bảng màu trong `themes.py`, không tự đặt màu ở từng màn.

| Việc | Sáng | Tối |
|---|---|---|
| Nền | #EDEBE7 | #302E2B |
| Mặt thẻ | #FFFFFF | #262522 |
| Nút, ô nhập | #F1EFEB | #3A3835 |
| Rê chuột vào nút | #E3E0DA | #474441 |
| Khay đặt quân cờ | #E3E0DA | #8F8B86 |
| Viền | #DAD6CF | #45423E |
| Chữ chính | #312E2B | #F2F1EF |
| Chữ phụ | #6B6762 | #A9A6A1 |
| Nút chính | #5F9A3C | #5F9A3C |

Mỗi màn chỉ có một nút chính màu xanh lá: "Bắt đầu", "Phân tích ván này", "Tải và phân tích", "Lưu".

Bốn màu bàn vẫn để người dùng chọn. Màu trên bàn dùng chung cho cả bốn:

| Việc | Màu |
|---|---|
| Ô đang chọn, nước vừa đi | vàng #FFFF33, trong 50% |
| Nước đi được | đen, trong 84%: chấm cho ô trống, vòng cho ô có quân ăn được |
| Vua bị chiếu | đỏ #E02828, tỏa từ giữa ô |
| Ô tự tô bằng chuột phải | đỏ cam #EB6150 |
| Mũi tên | cam #FFAA00 |

Vàng và đen để trong thì hợp với mọi màu bàn, vì màu ô bên dưới vẫn hiện qua.

## Vì sao đổi

Bảng cũ (12/12) là xanh đêm với nút xanh ngọc và nhấn vàng. Bàn cờ thì xanh lá. Hai họ màu lạnh đứng cạnh nhau nên bàn cờ trông như dán vào từ chỗ khác. Bảng mới lấy nền xám nâu trung tính và lấy luôn xanh lá của bàn làm màu nút, theo cách của chess.com. Thứ nổi nhất trên màn hình lúc này là bàn cờ.

## Lỗi chữ đen trong cài đặt khi để nền tối

| Thấy gì | Vì sao | Sửa thế nào |
|---|---|---|
| Mở danh sách trong Cài đặt thì chữ đen trên nền xanh đậm | Danh sách xổ xuống là một cửa sổ riêng của Qt (`QAbstractItemView`). Bảng màu chỉ tô ô chọn, chưa tô danh sách, nên nó lấy chữ đen của Windows | Tô cả `QComboBox QAbstractItemView` |
| Hộp hỏi và hộp PGN chữ kem trên nền trắng | Chữ lấy màu của app, còn nền chưa ai đặt nên lấy của Windows | Đặt nền cho mọi `QDialog` |

Gốc của cả hai: mỗi màn tự viết màu riêng, chỗ nào quên thì rơi về màu của Windows. Giờ cả app dùng đúng một bảng, `app_stylesheet`, đặt ở cửa sổ chính. Hộp thoại mở từ cửa sổ đó tự nhận theo. Nút nào cần kiểu khác thì khai `setProperty("role", "primary")`, không tự viết màu.

`setColorScheme` báo cho Windows biết app đang tối, nên thanh tiêu đề và hộp chọn file cũng tối.

## Chú ý khi viết màu và nút

- Màu trong suốt của Qt viết độ trong trước: `#AARRGGBB`. Web viết sau: `#RRGGBBAA`. Viết nhầm kiểu web thì Qt không báo lỗi mà ra màu khác. Nước đang đứng trong bảng phân tích từng gần như không thấy vì lỗi này. Dùng hàm `faded` trong `themes.py`, không tự nối chuỗi.
- Nút toàn app có lề ngang 14px. Nút chỉ có một ký hiệu thì dùng `role` là `icon`, lề bằng 0, nếu không hình bị cắt.
- Đổi `role` hoặc thuộc tính khác lúc app đang chạy thì Qt không tự vẽ lại. Gọi `restyle`.
- Nút mặc định (`:default`) chỉ đổi màu, không đổi cỡ chữ. Qt đo bề rộng nút trước khi biết nó là mặc định, nên chữ to hơn sẽ bị cắt.

## Chỗ trong code

- `src/chess/themes.py` — bảng màu, `app_stylesheet`, màu bàn
- `src/app/main_window.py` — `_apply_all_settings` đặt màu cho cả cửa sổ
- `src/chess/icons.py` — biểu tượng nét, tô theo màu chữ
- `tests/test_look.py` — chữ trong danh sách phải sáng khi nền tối
