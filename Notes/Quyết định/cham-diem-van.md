# Chấm điểm cả ván

Ngày: 01/01/2027. Sửa lần hai trong ngày: đủ tám nhãn, đổi cách tính accuracy.

![[cham-diem-van.png|600]]

Ván trong hình là Ván Opera của Morphy (Paris, 1858), do app chấm. Nước đang xem là 16.Qb8+, nước thí hậu nổi tiếng.

## Đã chọn

Mỗi nước đi được chấm qua ba bước, giống chấm một bài kiểm tra.

| Bước | Từ | Ra | Hàm |
|---|---|---|---|
| 1 | Điểm của Stockfish (centipawn) | Cơ hội thắng, 0 đến 100 | `win_chance` |
| 2 | Cơ hội thắng bị mất sau nước đi | Nhãn của nước đó | `move_label` |
| 3 | Nhãn của mọi nước | Accuracy: trung bình cộng điểm các nhãn | `game_accuracy` |

**Bước 1:** `100 / (1 + e^(-0,00368208 × điểm))`. Điểm lớn hơn 1000 thì coi là 1000. Sắp chiếu hết cũng tính là 1000. Công thức này của Lichess công bố.

**Bước 2 và 3:** tám nhãn, mỗi nhãn có một số điểm.

| Nhãn | Dấu | Khi nào | Điểm |
|---|---|---|---|
| Great | `!` | Đúng nước máy chọn, và là nước tốt duy nhất: đi nước tốt thứ hai đã mất từ 10 | 100 |
| Best | `★` | Đúng nước máy chọn | 100 |
| Excellent | `✓✓` | Mất dưới 2 | 90 |
| Good | `✓` | Mất từ 2 đến dưới 5 | 65 |
| Inaccuracy | `?!` | Mất từ 5 đến dưới 10 | 40 |
| Mistake | `?` | Mất từ 10 đến dưới 20 | 20 |
| Miss | `✗` | Mất từ 10, ngay sau khi đối thủ cũng mất từ 10, mà mình vẫn còn từ 40 cơ hội thắng | 10 |
| Blunder | `??` | Mất từ 20 | 0 |

"Mất" là số điểm cơ hội thắng bị mất, nhìn từ phía bên vừa đi.

Hai luật đi kèm:

- Ăn lại quân ngay trên ô vừa bị ăn thì không được Great. Nước đó ai cũng thấy.
- Nước chiếu hết luôn là Best trở lên. Có khi hai nước cùng chiếu hết mà máy chỉ nêu một.

## Tính tay một ví dụ

Ván rapid trên chess.com, bên Trắng, 25 nước.

Một nước: trước 24.Rg4 Trắng có 94 điểm cơ hội thắng, đi xong còn 11. Mất 83, quá mốc 20, nên là Blunder, được 0 điểm.

Cả ván:

| Nhãn | Số nước | Điểm mỗi nước | Cộng |
|---|---|---|---|
| Great | 2 | 100 | 200 |
| Best | 10 | 100 | 1000 |
| Excellent | 6 | 90 | 540 |
| Good | 4 | 65 | 260 |
| Mistake | 1 | 20 | 20 |
| Miss | 1 | 10 | 10 |
| Blunder | 1 | 0 | 0 |
| Tổng | 25 | | 2030 |

Accuracy = 2030 / 25 = **81,2**. Chess.com cho 80,7. Bảng đếm trên màn hình có đủ số để tự tính lại như vậy.

## Chess.com làm thế nào

**Nhãn thì họ công bố.** Họ dùng "Expected Points", từ 0 đến 1, cùng ý với cơ hội thắng ở đây. Mốc của họ: Best 0, Excellent tới 0,02, Good tới 0,05, Inaccuracy tới 0,10, Mistake tới 0,20, Blunder trên 0,20. Nhân 100 thì ra đúng các mốc trong bảng trên.

Great và Miss họ chỉ tả bằng lời: Great là nước quyết định ván cờ hoặc nước tốt duy nhất, Miss là không tận dụng lỗi của đối thủ. Hai mốc 10 và 40 là tự chọn. Số 10 lấy theo mốc Mistake: nếu nước tốt thứ hai đã là Mistake thì nước đang đi là nước tốt duy nhất.

**Accuracy thì họ giữ kín.** Họ chỉ nói công thức tên CAPS2, và muốn điểm "giống như được chấm bài kiểm tra ở trường", phần lớn nằm từ 50 đến 95. Vì vậy không chép được, chỉ làm cho gần.

Nguồn: [cách phân loại nước](https://support.chess.com/en/articles/8572705), [accuracy](https://support.chess.com/en/articles/8708970).

## Vì sao đổi cách tính accuracy

**Thấy gì.** Cùng một ván, chess.com cho 80,7 và 73,7, còn app cho 55,3 và 52,5.

**Vì sao.** Bản đầu lấy điểm từng nước theo công thức Lichess, rồi lấy nửa trung bình cộng, nửa trung bình điều hòa. Trong ván này trung bình cộng của Trắng là 90,8. Nhưng riêng nước 24.Rg4 chỉ được 0,8 điểm, kéo trung bình điều hòa xuống 19,8. Chia đôi thành 55,3. Một nước hỏng làm mất điểm của 24 nước còn lại.

Công thức không tính sai. Đã dựng lại đủ công thức Lichess và so với số Lichess công bố trên 225 ván: cả 440 lượt chơi đều khớp, lệch không quá 0,5. Lichess chấm gắt thật, chess.com thì nhẹ tay hơn.

Sai ở chỗ chọn: lúc đầu chỉ thử trên một ván rồi quyết định.

**Sửa thế nào.** Bỏ trung bình điều hòa. Mỗi nhãn một số điểm, accuracy là trung bình cộng. Nước hỏng chỉ mất phần của chính nó.

**Số điểm lấy từ đâu.** Từ 77 ván của mình đã được chess.com chấm sẵn:

1. Cho Stockfish chấm lại từng ván.
2. Dùng 32 ván đầu để tìm số điểm cho mỗi nhãn sao cho gần chess.com nhất, rồi làm tròn cho dễ nhớ.
3. Giữ 40 ván chưa dùng tới để kiểm tra. Nếu thử trên chính các ván đã dùng để tìm số thì kết quả đẹp là chuyện đương nhiên. Năm ván còn lại chấm xong đúng lúc đang chọn số nên bỏ ra, không tính vào bên nào.

Riêng Miss 10 điểm là tự chọn, đặt giữa Mistake và Blunder.

Kết quả trên 40 ván đó, tức 80 lượt chơi:

| | Cách cũ | Cách mới |
|---|---|---|
| Lệch trung bình so với chess.com | 9,4 | 5,0 |
| Lệch không quá 10 điểm | 49 / 80 | 72 / 80 |

Trong các ván mà hai bên chênh nhau từ 3 điểm, app và chess.com chỉ cùng một bên chơi tốt hơn ở 63 trên 68 ván.

## So từng loại nước với chess.com

Lấy 6 ván đã được chess.com phân tích, cộng bảng đếm của cả hai bên:

| Loại | Chess.com | App |
|---|---|---|
| Great (chess.com tính cả Brilliant) | 16 | 19 |
| Best và Excellent (chess.com tính cả Book) | 182 | 183 |
| Good | 32 | 48 |
| Inaccuracy | 32 | 33 |
| Mistake | 27 | 17 |
| Miss | 14 | 9 |
| Blunder | 20 | 19 |

Phần lớn các loại gần bằng nhau. Chỗ lệch rõ nhất: app xếp nhiều nước vào Good hơn, và ít Mistake, Miss hơn. Đây cũng là lý do accuracy của app thường cao hơn.

Trong ván ví dụ, hai nước Great của app là 13.Nf5 và 18.Rxc6. Chess.com cũng đánh dấu đúng hai nước đó, riêng 18.Rxc6 được lên Brilliant vì là nước thí quân.

Cột App lấy từ lần chấm riêng để đo, máy nghĩ kỹ hơn trong app một chút. Chess.com có vài nước không xếp loại nên tổng của họ ít hơn 5 nước.

## Còn khác chess.com ở đâu

Mục tiêu là tương đối giống, không phải giống hệt.

- App thường cho điểm cao hơn. Trên 77 ván chấm riêng để đo, cao hơn trung bình 3 điểm. Đưa 11 ván qua đúng cách chấm của app, mỗi thế chỉ nghĩ 0,3 giây, thì cao hơn trung bình 5 điểm.
- Ván ngắn dễ lệch: mỗi bên chỉ có 12 đến 18 nước thì một nhãn khác nhau đã đổi vài điểm.
- Ván chơi rất tệ thì lệch nhiều nhất, có ván app cho 74 mà chess.com cho 52.
- Chess.com xét cả trình độ người chơi khi tính Expected Points. Ở đây ai cũng chung một thước.
- Chưa có Brilliant và Book. Brilliant phải nhận ra thí quân có chủ ý. Book cần dữ liệu khai cuộc, để dành cho phần đồ thị khai cuộc.

## Vì sao không trừ thẳng điểm Stockfish

Mất hai tốt khi đang hơn chín tốt thì vẫn thắng. Mất hai tốt khi đang cân bằng thì thành thua. Đổi sang cơ hội thắng thì hai trường hợp ra khác nhau: từ +900 xuống +700 chỉ mất 3,6 điểm, từ +100 xuống -100 mất 18,2 điểm.

## Chạy engine thế nào

Mỗi thế trong ván được Stockfish nghĩ 0,3 giây. Ván 49 nước có 50 thế, chấm hết khoảng 16 giây. Nút hiện "Đang chấm 25/50", đồ thị dài dần từ trái sang phải.

Mỗi thế hỏi **hai** nước tốt nhất (MultiPV 2), vì Great cần biết nước tốt thứ hai kém bao nhiêu. Đổi lại, cùng 0,3 giây thì máy nhìn nông hơn một chút: độ sâu trung bình từ 18,9 xuống 16,4.

Chỉ có một Stockfish và nó làm một việc một lúc. Đang chấm thì phần gợi ý nước đi tạm nghỉ, chấm xong thì tự hiện lại. Trong lúc đó vẫn bấm xem được các nước khác. Bấm dừng thì phần đã chấm được giữ, lần sau chỉ chấm nốt phần thiếu.

Thế đã chiếu hết hoặc hòa thì không hỏi Stockfish, kết quả có sẵn rồi.

Đã thử chấm ngược từ cuối ván về đầu. So với lần nghĩ lâu hơn, 120 nước thì có 15 nhãn lệch, chấm xuôi là 19. Chênh ít nên giữ cách xuôi cho dễ hiểu.

## Mỗi lần chấm một khác

Stockfish chạy nhiều luồng nên hai lần nghĩ không giống hệt nhau. Chấm ván ví dụ bảy lần: Trắng từ 80,6 đến 83,0, Đen từ 76,2 đến 79,4. Lệch một đến ba điểm là bình thường.

Nhãn đổi khi phần mất nằm sát mốc. Trong ván đó 14.b3 có lúc là Miss, có lúc là Mistake, vì nước trước của đối thủ mất khoảng 10 đến 12, sát mốc 10.

Nghĩ lâu hơn thì ổn định hơn nhưng phải chờ lâu hơn. Con số nằm ở `time_ms` của `score_position`.

## Lỗi khó: nước hay nhất ván bị gọi là lỗi nặng

**Thấy gì.** Chấm Ván Opera, nước 15.Bxd7+ nổi tiếng của Morphy bị gắn `??`. Chạy lại thì lúc có lúc không, 5 trên 19 lần.

**Vì sao.** Cho Stockfish nghĩ 40 giây thì chính nó chọn 15.Bxd7+, cơ hội thắng 97,5 cả trước lẫn sau. Với 0,3 giây, ở thế trước nó đã thấy nước này tốt nhất. Sang thế sau, nó bắt đầu tìm lại và có lúc hết giờ khi chưa nhìn đủ xa, nên trả về +4 thay vì +10. Lấy hai con số đó trừ nhau thì ra "mất 16 điểm".

Lúc đầu nghĩ là app gửi lệnh sai cho Stockfish, vì trong app sai nhiều hơn khi gọi trực tiếp. Ghi lại toàn bộ lệnh thì hai bên giống hệt nhau, độ sâu trung bình cũng bằng nhau. Chạy thêm thì cách gọi trực tiếp cũng sai. Chỉ là may rủi.

**Sửa thế nào.** Nước đã đi trùng với nước máy chọn thì không thể là lỗi. `AnalysisGame.set_score` so hai điểm và giữ điểm tốt hơn cho bên vừa đi. Nhờ vậy nước trả lời của đối thủ cũng không bị tính oan.

## Các vấn đề khác gặp khi làm

| Thấy gì | Vì sao | Sửa thế nào |
|---|---|---|
| Ghi chú cũ viết "chess.com không công bố tiêu chí" nhãn khen | Chưa tìm kỹ đã kết luận. Họ có công bố, chỉ giấu công thức accuracy | Đọc trang hỗ trợ của họ, dùng đúng các mốc đó |
| Great xuất hiện quá nhiều | Cứ bị ăn quân thì ăn lại là "nước tốt duy nhất". Trên 77 ván có 148 nước như vậy, bên cạnh 237 nước Great thật | Ăn lại trên cùng ô thì chỉ là Best (`_takes_back`) |
| Nước chiếu hết có thể chỉ được Excellent | Hai nước cùng chiếu hết, máy chỉ nêu một nước | Nước có dấu `#` luôn tính là nước tốt nhất |
| Chấm ván 113 nước, mỗi nước chấm xong cửa sổ khựng 60 ms | Trước đây chỉ nước lỗi có nhãn. Giờ nước nào cũng có, nên bảng nước bị dựng lại toàn bộ sau mỗi nước | Chỉ dựng lại đúng hàng có nhãn đổi (`_replace_rows`), còn 11 ms |
| Ngôi sao và dấu tích trong nhãn bị nhòe, `✓✓` chật | Chữ in đậm làm các ký hiệu này dính nét | Ký hiệu dùng font Segoe UI Symbol, không in đậm |
| Cửa sổ nhỏ thì bảng nước chỉ còn hai hàng | Bảng tám nhãn cao hơn bảng ba nhãn | Đồ thị thấp lại, từ 84 xuống 64 |
| Test báo sai dù hai số nhìn như nhau: 24,88744990616516 và 24,887449906165156 | Máy tính làm tròn số lẻ, `100 - a` không bằng tuyệt đối | So gần đúng bằng `pytest.approx` |
| Ván 200 nước, mỗi lần vẽ lại bảng mất khoảng 100 ms | Muốn viết được `Nf3`, `python-chess` đi lại ván từ đầu cho từng nước | Mỗi nước chỉ viết một lần rồi nhớ lại (`_san`) |
| Bấm vào đồ thị, bàn đổi đúng nhưng bảng nước không cuộn tới | Bảng được dựng lại ngay lúc đó, Qt chưa xếp chỗ cho hàng mới | Đổi nước đang đứng thì chỉ tô lại hai nút. Cuộn sau 30 ms |
| Bảng nước nhảy lên nhảy xuống mỗi lần bấm | Các dòng gợi ý biến mất rồi hiện lại | Giữ sẵn chỗ cho đủ số dòng |

## Giữ cho đúng khi sửa sau này

- Điểm trong `AnalysisGame.scores` luôn nhìn từ phía Trắng. `chance_for` đổi sang phía cần xem.
- `set_score` cần thế trước đã có điểm, nên phải chấm theo thứ tự từ đầu ván.
- Khóa của `scores` là chính nút trong cây nước, không phải `id()`. Python có thể cấp lại một `id` cũ cho nút mới sau khi nút cũ bị xóa, lúc đó nước mới sẽ nhận nhầm điểm.
- Một lần chấm chỉ còn hiệu lực khi `_scoring_request` bằng `_request`. Mọi việc khác (về trang chủ, ván mới, dựng thế) đều tăng `_request`, nên không cần nhớ tắt cờ ở từng chỗ.
- Thêm nhãn mới thì sửa ba chỗ: `MARKS`, `LABEL_NAMES`, `LABEL_COLORS`.

## Chưa làm

- Brilliant và Book, xem phần "Còn khác chess.com ở đâu".
- Lưu điểm và nhãn vào file PGN.

## Chỗ trong code

- `src/feature/analysis/accuracy.py`: công thức, mốc nhãn và điểm mỗi nhãn, không dính tới giao diện
- `src/feature/analysis/game.py`: giữ điểm từng thế, tính nhãn (`label`) và accuracy của mỗi bên (`report`)
- `src/feature/analysis/session.py`: `score_game`, `on_position_scored`, `stop_scoring`
- `src/feature/analysis/review_box.py`: đồ thị, câu giải thích (`explain`), bảng đếm nhãn, nút chấm
- `src/feature/offline_play/ai/engine_manager.py`: `score_position`, hỏi hai nước tốt nhất
- `src/feature/offline_play/ai/lines.py`: `PositionScore`, kết quả của một thế
- `src/feature/offline_play/ai/worker.py`: `run_scoring`, chấm lần lượt trên luồng nền
- Màu nhãn: `LABEL_COLORS` trong `src/chess/themes.py`
- Test: `tests/test_accuracy.py`, `tests/test_scoring.py`, `tests/test_engine_queue.py`

Bước 1 đọc từ mã nguồn Lichess. Mã đó theo giấy phép AGPL nên chỉ dùng công thức và viết lại bằng Python, không chép code.
