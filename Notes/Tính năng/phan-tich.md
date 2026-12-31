# Phân tích ván

Trạng thái: đã chơi được

Người dùng làm được: đánh xong một ván thì bấm "Phân tích ván này", cả ván hiện sẵn trong bảng nước, đứng ở đầu ván, và máy tự chấm điểm từng nước. Chấm xong thì có đồ thị cơ hội thắng, accuracy của hai bên và số lỗi nhẹ, vừa, nặng; nước lỗi có dấu `?!`, `?`, `??` ngay trong bảng. Bấm vào đồ thị thì bàn về đúng nước đó, rê chuột thì hiện tên nước và phần trăm. Ván tự dựng thì bấm "Chấm điểm cả ván". Hoặc từ màn đầu mở Phân tích để tự dựng thế. Lúc dựng thế cờ, mặc định là bàn tay để kéo quân có sẵn; bấm một quân trong khay thì mới đặt quân đó, bấm ra chỗ khác hoặc kéo thả xong thì về bàn tay. Chọn lượt đi và quyền nhập thành. Gõ FEN hợp lệ thì bàn đổi ngay. Nút tải gửi thế đó cho engine. Trong lúc phân tích chỉnh được thời gian tối đa, số hướng đi và số luồng. Mỗi hướng đi là một dòng, đủ số dòng đã chọn, mũi tên bên phải mở đầy đủ. Ô điểm âm nền đen. Bấm một nước trong hướng đi thì nước đó vào ván. Bấm một nước trong bảng thì bàn về đúng thế đó. Bảng nước giữ nguyên khi lùi; đi hướng khác thì thành nhánh mới. Chuột phải trên một nước để bình luận, xóa, hoặc đưa lên dòng chính. Mũi tên nhỏ đi một nước, mũi tên lớn về đầu hoặc tới cuối dòng chính.

Code hiện tại: `src/feature/analysis/panel.py`, `src/feature/analysis/game.py`, `src/feature/analysis/session.py`, `src/feature/analysis/accuracy.py`, `src/feature/analysis/review_box.py`, `src/feature/offline_play/ai/lines.py`, `src/feature/offline_play/ai/engine_manager.py`, `src/chess/board_widget.py`

Đã chốt:
- Dùng cùng file Stockfish với [[choi-ai]], nhưng phân tích ở sức mạnh đầy đủ, xem [[phan-tich-suc-manh]]
- Dựng thế cờ xong mới chạy line. Thế không hợp lệ thì không gửi cho engine
- Khay quân kéo thả được, thả xong thì về bàn tay. Nút tẩy, xóa bàn, xoay, về thế ban đầu là icon
- Phân tích không khóa bàn. Nước tự đi hoặc nước bấm trong line được ghi từ thế gốc
- Quân trong khay theo bộ quân đang chọn. Màu do `app_stylesheet` lo, xem [[mau-giao-dien]]
- Mũi tên không lấy nước từ line. Cột phân tích giữ bề ngang cố định để bàn cờ không co giãn khi engine cập nhật
- Ván vừa đánh chuyển sang bằng PGN, nên giữ cả kết quả và thế bắt đầu. Bấm ← thì về trang chủ
- Bấm nhanh qua nhiều nước thì chỉ thế cuối được gửi cho engine, xem [[engine-uci]]
- Ván phân tích là cây nước của python-chess. Nước đã đi không mất khi lùi. Nước khác cùng một thế thành biến
- FEN đọc được thì cập nhật bàn ngay, chưa cần bấm tải. Cách dùng bàn và các lỗi giao diện nằm ở [[phan-tich-thao-tac]]

- Chấm cả ván: công thức, mốc nhãn và cách trộn accuracy nằm ở [[cham-diem-van]]
- Đang chấm thì gợi ý nước đi tạm nghỉ, vì chỉ có một Stockfish. Chấm xong tự hiện lại
- Đi thêm nước sau khi chấm thì chỉ chấm nốt phần thiếu. Nhánh phụ không được chấm

Còn lại:
- Nhãn khen: best, excellent, good, và miss. Phải tự đặt luật, xem [[cham-diem-van]]
- Lưu điểm và nhãn vào file PGN

![[Pasted image 20261125004351.png|529]]

Hình trên là giao diện của Chess.com để tham khảo. Công thức gốc của Lichess nằm trong `Tham khảo/Tham khảo 1 từ Claude.md`.
