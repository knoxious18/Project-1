# Đồng hồ và đi lại trong ván với bot

Ngày: 31/12/2026

## Đã chọn

- **Đi lại** khi đấu bot là quay về nước gần nhất của người. Bot vừa trả lời thì lùi hai nước, bot đang nghĩ thì lùi một. Hai người chơi thì vẫn lùi một nước.
- **Hết giờ** là một cách kết thúc ván, nằm trong `BoardManager` cạnh chiếu hết và hòa. Đồng hồ thì vẫn do `PlaySession` giữ.
- Bên hết giờ thua, trừ khi bên còn lại không đủ quân để chiếu hết. Lúc đó là hòa.
- Hết giờ rồi thì không đi lại được. Muốn chơi tiếp thì bấm Ván mới.
- Rời ván là dừng cả bot đang nghĩ lẫn đồng hồ, qua một hàm `stop_game`.
- Nạp FEN hoặc PGN trong ván với bot là bắt đầu lại từ thế đó: đồng hồ đầy lại, tới lượt bot thì bot đi.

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
- `src/feature/offline_play/session.py` — `on_undo`, `_plies_to_undo`, `_tick`, `stop_game`, `_continue_from_loaded_position`
- `tests/test_play_session.py` — mỗi lỗi ở bảng trên có một test
