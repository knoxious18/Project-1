# Phân tích dùng sức mạnh đầy đủ

Ngày: 11/12/2026

## Đã chọn

Màn phân tích luôn tắt `UCI_LimitStrength` và đặt `Skill Level` 20 trước khi xin các hướng đi. Không dùng 25 mức Elo của ván đấu với máy.

## Vì sao

Engine là một tiến trình dùng chung. Ván trước có thể còn để Elo 250 hoặc bật giới hạn sức mạnh. Nếu phân tích quên xóa cấu hình đó, các line sẽ là nước yếu, không phải đánh giá của Stockfish.

Điểm trên màn hình đổi về phía Trắng: số dương là Trắng hơn, giống cách đọc ở hình tham khảo. Engine dừng theo thời gian người dùng chọn, từ 1 đến 30 giây, mặc định 5. Dòng chữ depth cập nhật trong lúc máy đang nghĩ.

Bản đầu dừng ở độ sâu 18 hoặc khoảng 20 giây và luôn xin 3 hướng. Từ 12/12/2026 thời gian, số hướng (1 đến 5) và số luồng do người dùng chọn.
