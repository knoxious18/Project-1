# Cách dùng bàn khi phân tích

Ngày: 12/12/2026

## Đã chọn

Phân tích có hai màn, dùng chung một `BoardManager` và một Stockfish với ván đấu.

Dựng thế cờ mặc định là bàn tay: kéo quân đang có trên bàn, bấm ô trống không đặt thêm quân. Bấm một quân ở khay thì mới đặt quân đó. Kéo từ khay thả xuống bàn xong thì về bàn tay. Bấm lại quân đang chọn, bấm nút bàn tay, hoặc bấm chỗ trống thì bỏ chọn. FEN trong ô nhập, khi đã là FEN đọc được, cập nhật bàn ngay. Nút tải vẫn là bước gửi thế đó cho engine.

Lúc phân tích, người dùng đi được cả hai màu. Bảng nước là cây biến của `python-chess`, không phải một danh sách bị xóa khi lùi. Đi một nước khác cùng thế thì nước cũ còn, nước mới là nhánh. Mũi tên chỉ đi trên dòng chính của cây đó. Bấm một nước trong hướng đi của engine thì nước đó được ghi vào cây. Bấm một nước trong bảng thì bàn về đúng thế của nước ấy.

Điểm chỉ nằm trên ô của từng hướng đi. Số âm, hoặc chiếu hết cho đen, thì ô đó nền đen. Không ghi điểm đó sang bảng nước.

Ván vừa đánh mở thẳng ở màn phân tích, đứng ở đầu ván. Ván chưa xong thì hỏi trước, vì chuyển sang phân tích là ván đó dừng. Bấm ← từ một ván như vậy thì về trang chủ, không về màn dựng thế, vì màn dựng thế sẽ xóa hết nước.

## Vì sao

Hình tham khảo gần với Chess.com: dựng thế, vài hướng đi, rồi một bảng nước ở dưới. Phần đầu làm khóa bàn sau khi tải, và mỗi hướng đi là một nút liền, nên không đi tiếp và không bấm từng nước được.

Bảng nước nếu chỉ ghi đường đang đứng thì lùi một nước là mất các nước phía sau. Cây biến giữ được cả hai: lùi không xóa, và đi lệch thì ra nhánh mới. Thư viện đã có `GameNode.variations`, nước đầu là dòng chính, không cần tự viết cây.

Mũi tên không được lấy nước từ line. Line là gợi ý. Chỉ khi bấm đúng một nước trong line thì nước đó mới vào ván.

Ván đấu giữ nước trong một danh sách thẳng, phân tích giữ trong một cây. Nối hai bên bằng PGN thì không cần viết hàm đổi riêng: `BoardManager` đã xuất được PGN, `python-chess` đọc PGN ra đúng loại cây đang dùng. Kết quả và thế bắt đầu cũng đi theo.

Đứng ở đầu ván vì ván thường kết thúc bằng chiếu hết. Ở thế đó engine không còn nước nào để gợi ý, mở ra sẽ thấy trống.

## Khó khăn

Cột bên đổi bề ngang mỗi lần engine trả line mới, vì chữ dài và thanh cuộn làm layout tính lại. Bàn cờ ở cạnh đó bị to ra bé vào. Cách giữ là khóa bề ngang cột phân tích, và hướng đi không nằm trong khung cuộn: đủ bao nhiêu line thì hiện bấy nhiêu dòng.

Bấm nước trong bảng lúc đầu không đổi thế. Mã nước gửi qua tín hiệu kiểu số nguyên của Qt bị cắt, vì `id()` của Python lớn hơn số nguyên 32 bit. Phải gửi nguyên đối tượng Python, rồi mới tìm lại đúng nước.

Ký hiệu `!!`, `?`, `+-` và mục xóa đánh giá đã làm theo menu của Chess.com, rồi bỏ. Không có chỗ dùng trong ván này, menu chuột phải chỉ còn bình luận, xóa nước, và đưa nhánh lên dòng chính. Từ 01/01/2027 `?!`, `?`, `??` quay lại, nhưng do máy chấm chứ không tự gắn, xem [[cham-diem-van]]. Code của danh sách ký hiệu cũ đã xóa.

## Chỗ trong code

- `src/feature/analysis/panel.py` — khay quân, FEN, hướng đi, bảng nước, mũi tên
- `src/chess/board_widget.py` — bàn tay khi sửa thế, kéo quân từ khay
- `src/feature/analysis/session.py` — nối bàn với cây nước và với engine
- `src/feature/analysis/game.py` — cây nước
- `src/feature/offline_play/ai/engine_manager.py` — thời gian, số line, số luồng của lần phân tích
