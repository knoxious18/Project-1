# Tổng quan

Đọc file này trước khi mở code hoặc trước khi báo cáo. Nó chỉ trả lời hai câu: app gồm những phần nào, và một nước đi chạy qua đâu. Trạng thái từng tính năng nằm trong `Tính năng/`, lý do của từng lựa chọn nằm trong `Quyết định/`.

## RealChess là gì

Phần mềm chơi và phân tích cờ vua cài trên máy, viết bằng Python. Giao diện dùng PySide6 (Qt). Luật cờ dùng thư viện `python-chess`. Bot và phân tích dùng Stockfish, một chương trình riêng chạy bên cạnh app.

Ba thứ này không phải tự viết: luật cờ cơ bản, bộ não của Stockfish, và khung cửa sổ của Qt. Phần của RealChess là nối chúng lại: bàn cờ tự vẽ, ván đấu, đồng hồ, bot yếu hơn mức Stockfish cho phép, cây nước khi phân tích, và cách chấm điểm một ván.

## Từ cần biết

| Từ | Nghĩa |
|---|---|
| FEN | Một dòng chữ tả một thế cờ: quân ở đâu, tới lượt ai, còn nhập thành được không. Không nhớ các nước trước đó |
| PGN | File chữ ghi cả một ván: tên, kết quả, mọi nước đi |
| SAN | Cách người đọc nước đi: `Nf3`, `Qxf7#` |
| Nước UCI | Cách máy đọc nước đi: ô đi rồi ô đến, `g1f3` |
| Giao thức UCI | Bộ lệnh bằng chữ để app nói chuyện với Stockfish |
| Centipawn | Đơn vị điểm của engine. 100 là hơn khoảng một tốt |
| Cơ hội thắng | Điểm của engine đổi sang thang 0 đến 100. 50 là cân bằng |
| Nhãn | Tên loại của một nước đi: Great, Best, Excellent, Good, Inaccuracy, Mistake, Miss, Blunder |
| Accuracy | Điểm chung của một bên cho cả ván, 0 đến 100. Là trung bình điểm của các nhãn |
| MultiPV | Xin engine nhiều hướng đi cùng lúc, không chỉ hướng tốt nhất |
| Luồng nền | Chỗ chạy việc lâu mà cửa sổ vẫn bấm được. Trong Qt là `QThread` |
| Signal | Cách một phần của app báo tin cho phần khác, ví dụ "bàn cờ vừa đổi" |

## Các phần của app

| Phần | Việc của nó | Không được làm |
|---|---|---|
| `src/chess/board_manager.py` | Giữ thế cờ, kiểm tra luật, biết ván đã xong chưa | Biết gì về giao diện |
| `src/chess/board_widget.py` | Vẽ bàn, nhận chuột | Tự quyết một nước có hợp lệ không |
| `src/chess/themes.py`, `src/chess/pieces.py` | Mọi màu của app, hình quân cờ | Biết đang ở màn nào |
| `src/feature/offline_play/session.py` | Điều khiển một ván: lượt của ai, đồng hồ, đi lại | Tự nghĩ nước cho bot |
| `src/feature/offline_play/ai/` | Chạy Stockfish, chọn nước theo mức khó | Đụng vào bàn cờ |
| `src/feature/analysis/` | Dựng thế, cây nước, các hướng đi, chấm điểm cả ván | Dùng mức Elo của ván đấu |
| `src/app/main_window.py` | Mở cửa sổ, chuyển màn, chuyển tin giữa các phần | Chứa luật của từng tính năng |

Vì sao chia như vậy: [[kien-truc]].

## Một nước đi chạy qua đâu

### Người đi

1. `BoardWidget` nhận chuột. Bấm hoặc thả quân thì gọi `_attempt_move`.
2. Tốt tới hàng cuối thì hỏi phong cấp trước.
3. `BoardManager.make_move` kiểm tra luật. Sai thì báo lỗi, đúng thì ghi thêm một `MoveRecord`.
4. `BoardWidget` phát signal `board_changed`.
5. `PlaySession.on_move_made` tính giờ cho bên vừa đi. Sau đó `MainWindow.on_board_changed` gọi `PlaySession.refresh` để sửa lượt đi, bảng nước, quân đã ăn và FEN.

### Bot đi

6. Nếu là ván với bot và tới lượt bot, `PlaySession.on_ai_board_changed` khóa bàn rồi gửi thế cờ đi, kèm một số thứ tự (`request_id`).
7. `EngineService` chuyển yêu cầu sang luồng nền. `EngineManager.choose_move` hỏi Stockfish.
8. `RatedPlayStyle` chọn nước theo mức khó, xem [[elo-duoi-1320]].
9. Nước đi quay về `PlaySession.on_move_ready`. Số thứ tự đã cũ thì bỏ. Còn đúng thì bàn đi nước đó, và quay lại bước 4.

### Phân tích

1. Nước vừa đi, nước bấm trong hướng đi, hoặc nút mũi tên đều đổi vị trí đang đứng trong cây nước `AnalysisGame`.
2. `AnalysisSession._sync_position` đặt bàn cờ về đúng thế đó.
3. `AnalysisSession.start` hủy lần tìm cũ và gửi thế mới cho Stockfish.
4. Trong lúc nghĩ, kết quả về bốn lần mỗi giây. `AnalysisPanel.set_lines` vẽ lại các dòng.

### Chấm điểm cả ván

1. `AnalysisSession.score_game` lấy mọi thế trên dòng chính chưa có điểm và gửi một lần sang luồng nền.
2. `run_scoring` hỏi Stockfish hai nước tốt nhất của từng thế, mỗi thế 0,3 giây. Xong thế nào báo về thế đó.
3. `AnalysisGame.set_score` giữ điểm. `accuracy.py` đổi điểm thành cơ hội thắng, nhãn và accuracy.
4. `ReviewBox` vẽ lại đồ thị và bảng hai bên. Chấm hết thì quay về bước 3 của phần Phân tích.

## Thứ tự đọc

1. [[Ý tưởng]] để nhớ mình muốn làm gì
2. [[ban-co]], [[choi-ai]], [[phan-tich]], [[giao-dien]] để biết đã làm tới đâu
3. [[luat-hoa]], [[elo-duoi-1320]], [[engine-uci]], [[dong-ho-va-di-lai]], [[phan-tich-thao-tac]], [[cham-diem-van]], [[quan-co-va-ban-co]] là các chỗ khó, nên kể khi báo cáo
4. [[Nhật ký]] để kể lại quá trình theo ngày

## Test đang giữ điều gì

Chạy `pytest` trước khi ghi một việc là xong.

| File | Giữ cho đúng |
|---|---|
| `tests/test_board_manager.py` | Luật, hòa, hết giờ, quân đã ăn, FEN, PGN |
| `tests/test_difficulty.py` | 25 mức khó và cách chọn nước yếu |
| `tests/test_play_session.py` | Đi lại, đồng hồ, cộng giờ, nạp thế, đưa ván sang phân tích |
| `tests/test_look.py` | Đủ hình quân, chữ đọc được khi nền tối, phong cấp, xoay bàn |
| `tests/test_engine_queue.py` | Bấm nhanh thì chỉ thế cuối được tính, hủy chấm thì bỏ phần còn lại |
| `tests/test_analysis.py`, `tests/test_analysis_game.py` | Cách viết hướng đi, cây nước và nhánh |
| `tests/test_accuracy.py` | Mốc của tám nhãn, cách tính accuracy, nước máy chọn không phải lỗi |
| `tests/test_scoring.py` | Chấm cả ván trong app: dừng, chấm nốt, lỗi engine, bấm vào đồ thị |
| `tests/test_settings.py` | Lưu và đọc cài đặt, kể cả khi file hỏng |

## Tự hỏi trước khi gặp thầy

Trả lời được bằng lời của mình, không nhìn ghi chú, thì mới coi là nắm.

- Vì sao Stockfish chạy ở luồng nền? Nếu gọi thẳng thì cửa sổ ra sao? → [[engine-uci]]
- `request_id` để làm gì, nếu đã có lệnh hủy? → [[engine-uci]]
- Stockfish không nhận Elo dưới 1320, vậy mức 250 chơi yếu bằng cách nào? → [[elo-duoi-1320]]
- Con số 250 đó có phải Elo đo được không? → [[elo-duoi-1320]], đoạn cuối
- Vì sao không dùng luôn `claim_draw=True` của thư viện? → [[luat-hoa]]
- Hết giờ thì luôn thua phải không? → [[dong-ho-va-di-lai]]
- Đi lại một nước khi đấu bot thực ra lùi mấy nước? → [[dong-ho-va-di-lai]]
- Đồng hồ 3 | 2 cộng giờ cho ai, vào lúc nào? → [[dong-ho-va-di-lai]]
- Vì sao quân cờ được vẽ ra ảnh trước, không vẽ thẳng từ SVG? → [[quan-co-va-ban-co]]
- Lùi lại rồi đi nước khác khi phân tích thì nước cũ đi đâu? → [[phan-tich-thao-tac]]
- Accuracy tính thế nào? Thử tự tính lại từ bảng đếm trên màn hình → [[cham-diem-van]]
- Accuracy của app có giống chess.com không? Đã kiểm tra bằng cách nào? → [[cham-diem-van]]
- Vì sao phải giữ lại 40 ván không dùng tới khi chọn số điểm? → [[cham-diem-van]]
- Great khác Best ở đâu, Miss khác Mistake ở đâu? → [[cham-diem-van]]
- Mất hai tốt lúc nào là lỗi nặng, lúc nào không sao? → [[cham-diem-van]]
- Chấm lại cùng một ván, vì sao số có thể hơi khác? → [[cham-diem-van]]
- Vì sao xếp code theo tính năng, không theo tầng? → [[kien-truc]]
