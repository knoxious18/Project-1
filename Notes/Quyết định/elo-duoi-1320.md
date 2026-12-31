# Độ khó 25 mức, và cách chơi yếu hơn 1320

Ngày: 11/12/2026

## Đã chọn

Hộp độ khó có 25 mức, theo các mốc bot của Chess.com:

| Nhóm | Elo |
|---|---|
| Beginner | 250, 400, 550, 700, 850 |
| Intermediate | 1000, 1100, 1200, 1300, 1400, 1500 |
| Advanced | 1600, 1700, 1800, 1900 |
| Expert | 2000, 2100, 2200, 2300 |
| Master | 2400, 2500 |
| Grandmaster | 2600, 2700 |
| Super Grandmaster | 2900 |
| Maximum | 3200 |

Ba cách đánh, không trộn vào nhau:

- **1400 đến 2900:** gửi đúng số Elo đó vào `UCI_Elo`, bật `UCI_LimitStrength`. Stockfish tự chơi yếu. Không giới hạn độ sâu thêm, kẻo mức 1400 bị yếu hơn con số trên nhãn.
- **Maximum — 3200:** tắt giới hạn sức mạnh, `Skill Level` 20. Nhãn ghi 3200. Trần option `UCI_Elo` của bản engine này là 3190, còn mức này mạnh hơn trần vì không bị chặn Elo.
- **250 đến 1300:** không gửi Elo. Stockfish từ chối mọi số dưới 1320.

Code: `src/feature/offline_play/ai/difficulty.py`. Mặc định khi mở màn chọn bot là Intermediate — 1000.

## Vì sao không có Elo dưới 1320

Trong `stockfish/src/search.h`, `Skill` gắn mức 0 với khoảng 1320 và mức 19 với khoảng 3190. `UCI_Elo` chỉ nhận 1320–3190. Công thức đổi Elo sang skill còn bị kẹp, không bao giờ xuống dưới 0. `Skill Level` trên UCI cũng chỉ 0–20. Gửi 400 thì engine không nhận.

Nước “tệ” sẵn của Stockfish vẫn quá mạnh so với người mới. Kể cả nước đứng thứ 8–12, ở độ sâu vừa phải, hiếm khi thí quân trắng trợn. Muốn ra cảm giác 250 thì app phải tự chọn nước kém, sau khi engine đã chấm điểm.

## Cách mổ xẻ dưới 1320

Engine vẫn được để ở sức mạnh thật (`UCI_LimitStrength` tắt, `Skill Level` 20) để điểm số trung thực. App siết độ sâu và thời gian, xin nhiều nước một lúc (`MultiPV`), rồi `RatedPlayStyle` chọn một nước.

Mỗi mức yếu có năm số, theo thứ tự trong `_WEAK_BELOW_FLOOR`: độ sâu, thời gian nghĩ (ms), số nước xin về, xác suất đi bừa, nhiệt độ (centipawn).

| Elo | Sâu | ms | Số nước | Đi bừa | Nhiệt |
|---|---|---|---|---|---|
| 250 | 1 | 80 | 12 | 62% | 600 |
| 400 | 1 | 100 | 12 | 45% | 420 |
| 550 | 2 | 120 | 10 | 30% | 280 |
| 700 | 2 | 150 | 8 | 18% | 190 |
| 850 | 3 | 180 | 8 | 10% | 140 |
| 1000 | 4 | 220 | 6 | 6% | 100 |
| 1100 | 5 | 260 | 5 | 3,5% | 75 |
| 1200 | 6 | 320 | 4 | 2% | 55 |
| 1300 | 8 | 400 | 4 | 1% | 40 |

Hai lớp chọn nước:

1. **Đi bừa.** Tung xúc xắc. Nếu trúng, chọn đều trong mọi nước hợp lệ, kể cả nước thí hậu. Mức 250 trúng khoảng 6 lần trên 10. Đây là phần tạo ra người mới chơi, vì danh sách nước của engine không chứa những nước tệ đến mức đó.
2. **Chọn theo nhiệt.** Nếu không đi bừa, mỗi nước được một trọng số `e^(điểm / nhiệt)`. Điểm là centipawn theo phe đang đi. Nhiệt thấp thì gần như luôn lấy nước tốt. Nhiệt cao thì nước kém vẫn có cửa. Điểm bị chặn trong khoảng ±4 lần nhiệt, để một nước chiếu hết (điểm cực lớn) không bắt mức 250 phải nhìn thấy mate mọi lúc.

Từ 1400 trở lên, hai lớp này tắt. App lấy đúng nước đứng đầu mà Stockfish đã tự làm yếu bằng Elo.

Các con số dưới 1320 là thang của RealChess để gần với bot Chess.com. Chúng không phải Elo mà Stockfish đo và công bố.
