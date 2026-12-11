# Phần mềm: REALCHESS

> [!important] Tâm huyết nhất — đồ thị khai cuộc
> Phần này mình sẽ dồn sức hơn mọi tính năng khác. Phân tích trên máy mình là điểm hay của sản phẩm. Đồ thị khai cuộc là lý do mình làm RealChess.
>
> ==Tạo một kho để người dùng tự nuôi các biến đi quen của chính mình, và nhìn kho đó như một đồ thị, 2D và cả 3D nếu nhìn được. Khai cuộc có rất nhiều biến đúng, biến sai, có những đường đi khác nước nhưng giao nhau ở cùng một thế cờ. Đồ thị phải làm lộ ra những con đường chính xác, ít ỏi, dẫn tới chiến thắng.==
>
> Khi mở phần này, mình muốn thấy một bản đồ, không phải một danh sách nước trong sách:
>
> - Mỗi chấm là một thế cờ. Hai thứ tự nước khác nhau mà ra cùng một thế thì nhập thành một chấm. Đó chính là chỗ giao nhau.
> - Mỗi nét nối là một nước đi.
> - Hầu hết nét là biến phụ hoặc biến mình không chơi. Chỉ vài nét là đường của mình. Những nét đó phải nổi hơn tất cả phần còn lại của bản đồ.
> - Sách khai cuộc thường dừng sau vài nước đầu. Mình đi đến đâu, đồ thị mọc đến đó.
>
> Trạng thái việc làm nằm ở [[khai-cuoc]]. File đó chỉ để nhớ còn gì chưa code. Đoạn này mới là thứ cần giữ khi quay lại.

Ý tưởng: làm một phần mềm chơi cờ vua.

Điểm hay: giao diện tốt, đồ hoạ đẹp. Chưa nghĩ thêm.

Điểm hay hơn: chạy được offline và online, tích hợp AI Stockfish.

Điểm hay của sản phẩm: phân tích ván cờ trên máy mình, không trả tiền máy chủ như chess.com. Điều tâm huyết nhất là đồ thị khai cuộc, viết trong khối đầu file.

Chỗ in nghiêng là phần khó hoặc chưa nghĩ ra cách. Trạng thái từng mục nằm trong `Tính năng/`, không tick ở file này.

Mong muốn: phần mềm cài trên máy, không làm web app, để phân tích chạy offline.

## 1. Giao diện

Bàn cờ, quân, luật, nước đi hợp lệ, mũi tên, animation, chủ đề và kiểu quân: [[giao-dien]], [[ban-co]].

Còn trong ý tưởng: đồng hồ (rapid 10 phút, blitz 5 phút, bullet 1 phút, có cộng giờ), lưu cả ván đấu chứ không chỉ danh sách nước trên màn hình.

## 2. Gameplay

### Với AI, offline

[[choi-ai]]. Còn trong ý tưởng: bật hoặc tắt đồng hồ, gợi ý, đi lại, và *AI có phong cách chơi khác nhau*.

### Với người, một máy

[[ban-co]]. Hai người đi lần lượt trên cùng một bàn.

### *LAN*

Hai máy trong một phòng, tiện cho thi đấu: có giờ, tắt gợi ý, tắt đi lại. Ghi ở [[online]].

### *Online*

Tài khoản và cơ sở dữ liệu. Chơi như thi đấu. *Ghép trận và tính Elo* cần nhiều người chơi. Ghi ở [[online]].

## 3. *Phân tích*

Stockfish chạy trên máy người dùng. Cần accuracy, phân loại nước (best, excellent, good, inaccuracy, mistake, blunder, miss), và đồ thị đánh giá. Ghi ở [[phan-tich]].

## 4. Thư viện khai cuộc

Ý này đã viết đầy ở khối đầu file. Không rút lại thành một dòng ở đây. Việc còn code thì xem [[khai-cuoc]].

## 5. Để sau

Puzzle (chưa có nguồn đề), bạn bè và giải đấu, khoá học.
