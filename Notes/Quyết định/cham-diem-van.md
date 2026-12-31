# Chấm điểm cả ván

Ngày: 01/01/2027

![[cham-diem-van.png|600]]

Ván trong hình là Ván Opera của Morphy (Paris, 1858), do app chấm.

## Đã chọn

Mỗi nước đi được chấm qua ba bước. Bước 1 và 2 theo công thức Lichess công bố, bước 3 là lựa chọn của dự án.

| Bước | Từ | Ra | Hàm trong `accuracy.py` |
|---|---|---|---|
| 1 | Điểm của Stockfish (centipawn) | Cơ hội thắng của Trắng, 0 đến 100 | `win_chance` |
| 2 | Cơ hội thắng bị mất sau nước đi | Điểm của nước đó, 0 đến 100, và nhãn | `move_points`, `move_label` |
| 3 | Điểm mọi nước của một bên | Accuracy của bên đó | `game_accuracy` |

**Bước 1:** `100 / (1 + e^(-0,00368208 × điểm))`. Điểm lớn hơn 1000 thì coi là 1000. Sắp chiếu hết cũng tính là 1000.

**Bước 2:** `103,1668 × e^(-0,04354 × phần mất) - 2,1669`, rồi chặn trong khoảng 0 đến 100.

**Bước 3:** cộng trung bình cộng với trung bình điều hòa rồi chia đôi.

Nhãn chỉ nhìn phần cơ hội thắng bị mất:

| Mất từ | Nhãn | Trên màn hình | Tên quen dùng |
|---|---|---|---|
| 5 điểm | `?!` | Lỗi nhẹ | Inaccuracy |
| 10 điểm | `?` | Lỗi vừa | Mistake |
| 15 điểm | `??` | Lỗi nặng | Blunder |

## Tính tay một ví dụ

Trắng đang hơn một tốt (+100), đi hỏng thành kém một tốt (-100).

1. Cơ hội thắng từ 59,1 xuống 40,9. Mất 18,2 điểm.
2. Mất quá 15 nên là `??`. Điểm của nước: `103,1668 × e^(-0,04354 × 18,2) - 2,1669` = 44,5.
3. Giả sử cả ván Trắng có ba nước được 100, 100 và 10 điểm. Trung bình cộng là 210 / 3 = 70. Trung bình điều hòa là 3 / (1/100 + 1/100 + 1/10) = 25. Accuracy là (70 + 25) / 2 = 47,5.

Ví dụ ở bước 3 cũng là một test.

## Vì sao

**Vì sao không trừ thẳng điểm Stockfish?** Mất hai tốt khi đang hơn chín tốt thì vẫn thắng. Mất hai tốt khi đang cân bằng thì thành thua. Đổi sang cơ hội thắng thì hai trường hợp ra khác nhau: từ +900 xuống +700 chỉ mất 3,6 điểm, từ +100 xuống -100 mất 18,2 điểm.

**Vì sao trộn hai loại trung bình?** Trung bình cộng quá dễ dãi: ván có 40 nước, 6 nước hỏng nặng vẫn bị 34 nước bình thường che đi. Trung bình điều hòa thì ngược lại, vài nước rất tệ kéo nó xuống mạnh. Trên một ván Trắng mắc 6 lỗi nặng, đo được: chỉ trung bình cộng 79,0, trộn hai loại 62,5, công thức đầy đủ của Lichess 57,6.

**Vì sao không chép đủ công thức Lichess?** Lichess thay trung bình cộng bằng trung bình có trọng số, nước đi lúc thế cờ biến động mạnh thì tính nặng hơn. Trọng số là độ lệch chuẩn trên từng đoạn vài thế cờ. Cách trộn hai trung bình cho kết quả gần đó mà giải thích được trong hai câu.

## Khác Lichess ở đâu

- Accuracy không khớp từng số với Lichess, vì bước 3 khác và vì thời gian nghĩ khác.
- Lichess xét riêng trường hợp chiếu hết: đang có chiếu hết mà bỏ lỡ, hoặc để đối thủ có chiếu hết. RealChess chỉ có một luật là phần cơ hội thắng bị mất. Vì vậy đang kém 6 tốt mà đi vào thế bị chiếu hết thì ở đây là `?!`, còn Lichess ghi `??`.
- Trung bình điều hòa phải chia cho từng điểm, nên nước 0 điểm được tính là 1. Con số 1 này là tự chọn.

Công thức đọc từ mã nguồn Lichess (`AccuracyPercent.scala`, `Advice.scala`, `eval.scala`). Mã nguồn đó theo giấy phép AGPL nên chỉ dùng công thức và viết lại bằng Python, không chép code.

## Chạy engine thế nào

Mỗi thế trong ván được Stockfish nghĩ 0,3 giây. Ván 78 nước có 79 thế, chấm hết khoảng 25 giây. Nút hiện "Đang chấm 39/79", đồ thị dài dần từ trái sang phải.

Chỉ có một Stockfish và nó làm một việc một lúc. Đang chấm thì phần gợi ý nước đi tạm nghỉ, chấm xong thì tự hiện lại. Trong lúc đó vẫn bấm xem được các nước khác. Bấm dừng thì phần đã chấm được giữ, lần sau chỉ chấm nốt phần thiếu.

Thế đã chiếu hết hoặc hòa thì không hỏi Stockfish, kết quả có sẵn rồi.

Đã thử chấm ngược từ cuối ván về đầu. So với lần nghĩ lâu hơn, 120 nước thì có 15 nhãn lệch, chấm xuôi là 19. Chênh ít nên giữ cách xuôi cho dễ hiểu.

## Mỗi lần chấm một khác

Stockfish chạy nhiều luồng nên hai lần nghĩ không giống hệt nhau. Chấm cùng một ván sáu lần: Trắng từ 65,9 đến 67,3, số lỗi nặng từ 7 đến 9. Accuracy lệch khoảng một điểm rưỡi là bình thường. Nhãn đổi khi phần mất nằm sát mốc 5, 10 hoặc 15.

Nghĩ lâu hơn thì ổn định hơn nhưng phải chờ lâu hơn. Con số nằm ở `time_ms` của `score_position`.

## Lỗi khó: nước hay nhất ván bị gọi là lỗi nặng

**Thấy gì.** Chấm Ván Opera, nước 15.Bxd7+ nổi tiếng của Morphy bị gắn `??`. Chạy lại thì lúc có lúc không, 5 trên 19 lần.

**Vì sao.** Cho Stockfish nghĩ 40 giây thì chính nó chọn 15.Bxd7+, cơ hội thắng 97,5 cả trước lẫn sau. Với 0,3 giây, ở thế trước nó đã thấy nước này tốt nhất. Sang thế sau, nó bắt đầu tìm lại và có lúc hết giờ khi chưa nhìn đủ xa, nên trả về +4 thay vì +10. Lấy hai con số đó trừ nhau thì ra "mất 16 điểm".

Lúc đầu nghĩ là app gửi lệnh sai cho Stockfish, vì trong app sai nhiều hơn khi gọi trực tiếp. Ghi lại toàn bộ lệnh thì hai bên giống hệt nhau, độ sâu trung bình cũng bằng nhau. Chạy thêm thì cách gọi trực tiếp cũng sai. Chỉ là may rủi.

**Sửa thế nào.** Nước đã đi trùng với nước máy chọn thì không thể là lỗi. `AnalysisGame.set_score` so hai điểm và giữ điểm tốt hơn cho bên vừa đi. Nhờ vậy nước trả lời của đối thủ cũng không bị tính oan. Thử trên ba ván (Opera, Immortal, Evergreen), mỗi ván hai lần: số nhãn lệch bằng hoặc ít hơn trước, không lần nào nhiều hơn.

## Các lỗi khác gặp khi làm

| Thấy gì | Vì sao | Sửa thế nào |
|---|---|---|
| Điểm nước đi lệch với công thức gốc | Lichess cộng thêm 1 điểm ở cuối. Lúc rút gọn, số 1 bị cộng nhầm vào hệ số nhân (104,1668) thay vì vào số cuối (-3,1669 + 1 = -2,1669) | Test `test_move_points_match_the_published_lichess_formula` so bảy mốc |
| Ván 200 nước, mỗi lần vẽ lại bảng mất khoảng 100 ms | Muốn viết được `Nf3`, `python-chess` đi lại ván từ đầu cho từng nước | Mỗi nước chỉ viết một lần rồi nhớ lại (`_san`), còn khoảng 2 ms |
| Bấm vào đồ thị, bàn đổi đúng nhưng bảng nước không cuộn tới | Bảng được dựng lại ngay lúc đó, Qt chưa xếp chỗ cho hàng mới | Chỉ dựng lại khi nước hoặc nhãn đổi. Đổi nước đang đứng thì chỉ tô lại hai nút. Cuộn sau 30 ms |
| Bảng nước nhảy lên nhảy xuống mỗi lần bấm | Các dòng gợi ý biến mất rồi hiện lại | Giữ sẵn chỗ cho đủ số dòng |

## Giữ cho đúng khi sửa sau này

- Điểm trong `AnalysisGame.scores` luôn nhìn từ phía Trắng. Chỉ `lost_chance` đổi sang phía bên vừa đi.
- `set_score` cần thế trước đã có điểm, nên phải chấm theo thứ tự từ đầu ván.
- Khóa của `scores` là chính nút trong cây nước, không phải `id()`. Python có thể cấp lại một `id` cũ cho nút mới sau khi nút cũ bị xóa, lúc đó nước mới sẽ nhận nhầm điểm.
- Một lần chấm chỉ còn hiệu lực khi `_scoring_request` bằng `_request`. Mọi việc khác (về trang chủ, ván mới, dựng thế) đều tăng `_request`, nên không cần nhớ tắt cờ ở từng chỗ.

## Chưa làm

- Các nhãn khen (best, excellent, good) và miss. Chess.com không công bố tiêu chí, nên muốn có thì phải tự đặt luật.
- Lưu điểm và nhãn vào file PGN.

## Chỗ trong code

- `src/feature/analysis/accuracy.py`: ba công thức và mốc nhãn, không dính tới giao diện
- `src/feature/analysis/game.py`: giữ điểm từng thế, tính nhãn và accuracy của mỗi bên
- `src/feature/analysis/session.py`: `score_game`, `on_position_scored`, `stop_scoring`
- `src/feature/analysis/review_box.py`: đồ thị, bảng hai bên, nút chấm
- `src/feature/offline_play/ai/engine_manager.py`: `score_position`
- `src/feature/offline_play/ai/worker.py`: `run_scoring`, chấm lần lượt trên luồng nền
- Màu nhãn: `LABEL_COLORS` trong `src/chess/themes.py`
- Test: `tests/test_accuracy.py`, `tests/test_scoring.py`, `tests/test_engine_queue.py`
