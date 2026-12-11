# Luật hòa: không dùng claim_draw=True

Ngày: ghi trong EXP 1, lưu lại ngày 11/12/2026

## Đã chọn

`BoardManager.get_status()` gọi `board.outcome(claim_draw=False)`, rồi tự kiểm tra `is_repetition(3)` và `is_fifty_moves()`.

## Vì sao

`outcome(claim_draw=True)` của python-chess báo hòa ngay khi bên đến lượt *có một nước* tạo ra lần lặp thứ ba hoặc chạm luật 50 nước, kể cả khi nước đó chưa đi. Test lặp thế cờ bị báo hòa sớm một nửa nước.

Trên bàn, hòa chỉ hiện sau khi nước gây lặp thứ ba, hoặc nước thứ 50, đã được thực hiện. Chiếu hết, hết nước, thiếu lực, lặp 5 lần và luật 75 nước vẫn lấy từ `outcome`.

Chi tiết ca test: `Lưu trữ/EXP1.md`, mục “Vấn đề kỹ thuật”.
