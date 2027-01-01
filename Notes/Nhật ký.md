# Nhật ký

Chỉ thêm mục mới ở cuối file. Cách viết nằm ở [[Cách ghi]]. Trạng thái từng tính năng nằm trong `Tính năng/`.

## 25/11/2026
- Tính năng / ban-co: bàn cờ, luật, lưu nước đi, nhập xuất PGN và FEN
- Tính năng / giao-dien: nước đi hợp lệ, mũi tên, highlight ô, đổi màu bàn, chọn tốc độ animation
- Checklist cũ còn để trống mục đổi kiểu quân. Đối chiếu code ngày 11/12/2026 thì kiểu quân đã có, ghi ở mục giao diện bên dưới

## 28/11/2026
- Tính năng / giao-dien: giữ quân rồi bấm chuột phải thì thả quân về ô cũ
- Tính năng / giao-dien: cửa sổ intro, sáng/tối
- Checklist cũ còn để trống mục chơi với AI. Phần chọn màu và độ khó đã có trong code, ghi ngày 11/12/2026

## 11/12/2026
- Đối chiếu code với checklist cũ: kiểu quân (cổ điển, tối giản, ấm áp) và ván AI (chọn quân, 8 mức, tìm nước trên luồng nền) đã có
- Quyết định: [[kien-truc]] — từ giờ xếp theo layered dọc (theo tính năng), luật cờ và chỗ lưu dữ liệu dùng chung
- Sắp lại Notes theo [[Cách ghi]]. Bản EXP và checklist cũ chuyển vào `Lưu trữ/`
- Tính năng / choi-ai: 25 mức Elo theo mốc Chess.com, từ Beginner 250 đến Maximum 3200
- Quyết định: [[elo-duoi-1320]] — Stockfish không đánh dưới 1320, app tự xin nhiều nước rồi chọn nước yếu hơn
- Tính năng / phan-tich: dựng thế cờ, rồi hiện 3 hướng đi của Stockfish
- Quyết định: [[phan-tich-suc-manh]] — phân tích không dùng mức Elo của ván đấu

## 12/12/2026
- Tính năng / phan-tich: khay quân hiện quân đang chọn và kéo được xuống bàn; lúc phân tích đi được quân, bấm một nước trong line thì bàn nhảy tới thế đó và ghi lại nước đã đi
- Tính năng / phan-tich: dựng thế cờ mặc định là bàn tay; mũi tên chỉ đi trong ván đã lưu; bỏ tab Ván đấu và Khai cuộc
- Tính năng / phan-tich: cài thời gian, số line, số luồng; hướng đi gọn một dòng; bảng nước giữ nhánh và menu chuột phải
- Tính năng / phan-tich: bấm nước trong bảng thì về đúng thế đó; điểm chỉ hiện khi bấm một hướng đi
- Tính năng / phan-tich: giãn cột nước đi, bỏ ký hiệu trên menu chuột phải, mũi tên điều hướng vẽ bằng icon
- Tính năng / phan-tich: đủ các hướng đi không cuộn; điểm âm tô ô đen; bỏ mục xóa đánh giá
- Tính năng / phan-tich: FEN hợp lệ cập nhật bàn ngay; bỏ điểm ghi từ hướng đi
- Quyết định: [[phan-tich-thao-tac]] — bàn tay, cây nước, và các lỗi giao diện khi làm phân tích
- Quyết định: [[kien-truc]] — chuyển ván người, chơi AI, phân tích và phần dùng chung sang cùng một cây dọc
- Tính năng / giao-dien: màn đầu còn ba biểu tượng; Play mới chọn online, hai người hoặc bot; thiết lập bot nằm cùng cửa sổ
- Tính năng / giao-dien: hiện tên REALCHESS và chữ trên nút; vạch mức Elo; vào chơi là ván mới
- Quyết định: [[mau-giao-dien]] — sáng tối cùng một bảng màu, nút xanh ngọc, vàng làm điểm nhấn, màu trạng thái trên bàn dùng chung

## 31/12/2026
- Tính năng / choi-ai: sửa đi lại, hết giờ, đồng hồ chạy ngầm và nạp thế tới lượt bot
- Quyết định: [[dong-ho-va-di-lai]] — hết giờ là một cách kết thúc ván trong `BoardManager`; đi lại là quay về nước của người
- Tính năng / phan-tich: nút "Phân tích ván này" đưa cả ván vừa đánh sang phân tích
- Quyết định: [[phan-tich-thao-tac]] — chuyển ván bằng PGN, đứng ở đầu ván
- Quyết định: [[engine-uci]] — bấm nhanh thì bỏ các yêu cầu cũ còn xếp hàng, chờ 5,4 giây xuống 0,4 giây
- Tính năng / giao-dien: nước đang đứng tô rõ, nút mũi tên và bánh răng không còn bị cắt, xem chú ý trong [[mau-giao-dien]]
- Thêm [[Tổng quan]]. Đối chiếu ghi chú với code: sửa chỗ đã cũ trong [[phan-tich-suc-manh]], [[engine-uci]], [[kien-truc]], [[elo-duoi-1320]], [[ban-co]], [[choi-ai]]

## 01/01/2027
- [[Cách ghi]]: thêm mục "Khi nào commit". Commit trên máy khi xong trọn một việc, push sau khi đã tự dùng thử
- Tính năng / giao-dien: làm lại màn đầu, màn ván đấu và cột phân tích theo cách bày của chess.com; phong cấp chọn ngay trên bàn
- Quyết định: [[quan-co-va-ban-co]] — thay quân tự vẽ bằng bốn bộ SVG có giấy phép mở; vẽ quân ra ảnh trước, mỗi lần vẽ bàn từ 19 ms xuống 2 ms
- Quyết định: [[mau-giao-dien]] — nền xám nâu, nút xanh lá theo bàn cờ; sửa chữ đen trong Cài đặt và các hộp thoại khi để nền tối
- Tính năng / ban-co: hai người chơi chọn được thời gian; thanh người chơi có quân đã ăn và điểm chênh lệch
- Quyết định: [[dong-ho-va-di-lai]] — sáu mức thời gian dùng chung cho bot và hai người, cộng giờ cho bên vừa đi
- Tính năng / phan-tich: chấm điểm cả ván, có đồ thị cơ hội thắng, accuracy hai bên và dấu lỗi trong bảng nước
- Quyết định: [[cham-diem-van]] — công thức theo Lichess, accuracy là nửa trung bình cộng nửa trung bình điều hòa; sửa lỗi nước hay nhất ván bị gọi là lỗi nặng
- Tính năng / phan-tich: bảng nước tự cuộn tới nước đang xem và không nhảy khi gợi ý thay đổi; ba ô tùy chọn gom vào một hàng
- Tính năng / phan-tich: đủ tám loại nước, thêm Great, Best, Excellent, Good và Miss; có câu giải thích nước đang xem và bảng đếm hai bên
- Quyết định: [[cham-diem-van]] — accuracy chấm quá gắt: cùng một ván chess.com cho 80,7 còn app cho 55. Một nước hỏng kéo cả ván xuống vì trung bình điều hòa. Đổi thành trung bình cộng điểm các nhãn, thử trên 40 ván chưa dùng tới thì lệch trung bình từ 9,4 xuống 5,0
- Quyết định: [[cham-diem-van]] — sửa chỗ ghi sai "chess.com không công bố tiêu chí": họ có công bố mốc của từng nhãn, chỉ giữ kín công thức accuracy
- Vấn đề gặp và đã sửa: ăn lại quân bị tính là Great; nước nào cũng có nhãn làm bảng nước khựng 60 ms mỗi lần chấm, còn 11 ms; ký hiệu in đậm bị nhòe. Bảng đầy đủ ở [[cham-diem-van]]
- Quyết định: [[cham-diem-van]] — so bảng đếm từng loại nước với chess.com trên 6 ván: Great, Best, Inaccuracy, Blunder gần bằng nhau; app ít Mistake và Miss hơn
