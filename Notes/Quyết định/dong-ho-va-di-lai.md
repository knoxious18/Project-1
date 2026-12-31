# Đồng hồ và đi lại

Ngày: 31/12/2026. Thêm giờ cho hai người và cộng giờ: 01/01/2027

## Đã chọn

- **Đi lại** khi đấu bot là quay về nước gần nhất của người. Bot vừa trả lời thì lùi hai nước, bot đang nghĩ thì lùi một. Hai người chơi thì vẫn lùi một nước.
- **Hết giờ** là một cách kết thúc ván, nằm trong `BoardManager` cạnh chiếu hết và hòa. Đồng hồ thì vẫn do `PlaySession` giữ.
- Bên hết giờ thua, trừ khi bên còn lại không đủ quân để chiếu hết. Lúc đó là hòa.
- Hết giờ rồi thì không đi lại được. Muốn chơi tiếp thì bấm Ván mới.
- Rời ván là dừng cả bot đang nghĩ lẫn đồng hồ, qua một hàm `stop_game`.
- Nạp FEN hoặc PGN trong ván với bot là bắt đầu lại từ thế đó: đồng hồ đầy lại, tới lượt bot thì bot đi.

## Chọn thời gian và cộng giờ

Ván với bot và ván hai người dùng chung sáu mức trong `time_control.py`: không giới hạn, 1, 3 | 2, 5, 10, 15 | 10. Số trước là phút của mỗi bên. Số sau là giây được cộng sau mỗi nước.

Cộng giờ để ván không thua chỉ vì hết giờ khi thế cờ đang thắng: đi mỗi nước dưới số giây đó thì đồng hồ không bao giờ cạn.

Đồng hồ được xem lại năm lần mỗi giây (`_tick`), trừ vào bên tới lượt. Lúc một nước vừa đi xong thì lượt đã sang bên kia, nên `on_move_made` phải làm hai việc theo thứ tự:

1. Trừ nốt khoảng từ lần xem cuối tới lúc đi, tối đa 0,2 giây, cho **bên vừa đi**. Bỏ bước này thì bên kia bị trừ oan.
2. Cộng giờ cho bên vừa đi.

Signal `board_changed` nối tới `on_move_made` trước, rồi mới tới `on_board_changed`. Đi lại, nạp FEN và ván mới không phát signal này, nên không được cộng giờ.

Đi lại không trả lại thời gian đã dùng.

## Các lỗi dẫn tới lựa chọn này

| Thấy gì | Vì sao | Sửa thế nào |
|---|---|---|
| Bấm Đi lại, bot đi lại ngay, nước của mình vẫn còn | Chỉ lùi một nước, tức là nước của bot. Lùi xong thì tới lượt bot, nên bot đi tiếp | `_plies_to_undo` đếm ngược tới nước gần nhất của người |
| Hết giờ mà màn hình vẫn ghi "Lượt Trắng", PGN không có kết quả | Chỉ có `PlaySession` biết là hết giờ. Phần luật vẫn tưởng ván đang chạy | `BoardManager.declare_timeout`, rồi `get_status` trả về người thắng |
| Đang phân tích thì bàn bị khóa | Về trang chủ chỉ hủy bot, đồng hồ của ván cũ chạy ngầm. Hết giờ thì nó khóa bàn dùng chung | `stop_game` dừng cả hai |
| Nạp FEN tới lượt bot thì ván đứng im | Nạp xong chỉ vẽ lại màn hình, không báo bàn cờ đã đổi | Nạp xong gọi `on_board_changed` như một nước đi thường |
| Chiếu hết rồi Đi lại thì đồng hồ không chạy | Ván xong thì đồng hồ dừng, không ai bật lại | `_start_clock` sau khi đi lại |

Lỗi hết giờ và lỗi nạp FEN cùng một gốc: ván đấu có chuyện mới mà chỉ một phần của app biết. Khi thêm một cách kết thúc ván mới, thêm vào `get_status` thì phần chữ, khóa bàn, đồng hồ và PGN tự đúng theo.

## Vì sao hết giờ có lúc là hòa

Luật FIDE: không thể thắng nếu không có cách nào chiếu hết, dù đối thủ hết giờ. Ví dụ chỉ còn một vua. `python-chess` có sẵn `has_insufficient_material(màu)` để hỏi điều này cho từng bên. Hàm đó chỉ nhìn số quân còn lại, không xét thế cờ bị khóa.

## Chưa làm

Bot không nhìn đồng hồ. Mỗi nước nó nghĩ một khoảng cố định theo mức khó, tối đa 1,5 giây, nên ván 1 phút kéo dài thì bot vẫn có thể hết giờ. `EngineManager.choose_move` đã nhận được thời gian còn lại (`wtime_ms`, `btime_ms`), chỉ chưa có chỗ nào gửi vào.

## Chỗ trong code

- `src/chess/board_manager.py` — `declare_timeout`, `get_status`
- `src/feature/offline_play/time_control.py` — sáu mức thời gian
- `src/feature/offline_play/session.py` — `on_undo`, `_plies_to_undo`, `_tick`, `on_move_made`, `stop_game`, `_continue_from_loaded_position`
- `tests/test_play_session.py` — mỗi lỗi ở bảng trên có một test
