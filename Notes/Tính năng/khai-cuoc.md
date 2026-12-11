# Thư viện khai cuộc

Trạng thái: chưa làm

Đây là phần tâm huyết nhất của project. Bản muốn giữ khi đọc lại nằm ở đầu [[Ý tưởng]], khối “đồ thị khai cuộc”. File này chỉ ghi việc còn code, không thay đoạn đó.

Ý muốn giữ lại: kho biến đi của chính người dùng, nhìn như đồ thị 2D hoặc 3D. Mỗi chấm là một thế cờ, mỗi nét là một nước. Các đường khác thứ tự nhưng cùng thế thì gặp nhau tại một chấm. Vài đường chính xác phải nổi hơn đám biến còn lại, và đồ thị dài hơn vài nước đầu của sách khai cuộc.

Đã chốt:
- Chưa có mã, chưa chọn chỗ lưu

Còn lại:
- Mỗi nút là một thế cờ (FEN), mỗi cạnh là một nước. Cây này dùng chung nhu cầu với [[ban-co]] khi lịch sử không còn là một đường thẳng
- Đánh giá engine và thống kê thắng thua trên từng cạnh
- Gợi ý lưu bằng SQLite nằm trong bài tham khảo, chưa phải quyết định của project
