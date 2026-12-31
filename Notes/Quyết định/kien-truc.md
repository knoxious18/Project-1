# Kiến trúc: layered dọc theo tính năng

Ngày: 11/12/2026

## Đã chọn

Từ giờ code xếp theo tính năng (layered dọc), như cây trong sơ đồ: `offline play`, `settings`, sau này `analysis` và `multiplayer`. Bên trong một tính năng mới đặt controller và service của tính năng đó.

Hai chỗ dùng chung, không nhân bản theo feature:

- Model luật cờ (`BoardManager`, FEN, PGN) đứng một chỗ, vì 1v1, AI, phân tích và online cùng dùng một luật
- Repo lưu file hoặc database đứng một chỗ (`settings.json`, sau này ván đã lưu và khai cuộc)

## Vì sao không tiếp tục layered ngang

Code hiện tại là layered ngang: `src/core`, `src/engine`, `src/ui`. Cách này đúng lúc chỉ có bàn cờ và luật. Nó bắt đầu chật khi `MainWindow` vừa vẽ màn hình, vừa biết thế nào là ván người, ván AI, hủy tìm kiếm, nạp FEN. Phân tích, đồng hồ và khai cuộc mà thêm vào cùng file thì mỗi tính năng mới lại sửa chung một cửa sổ.

Trục việc tiếp theo là thêm tính năng, không phải thêm một tầng thứ năm cho cả app. Xếp dọc thì sửa AI chỉ mở folder AI.

## Cách áp dụng để khỏi sai sơ đồ

Sơ đồ mẫu chỉ có nhánh login là đủ controller, model, service, repo. Các nhánh khác để trống bớt. Làm giống hệt bốn folder cho mọi tính năng sẽ ra thư mục rỗng.

- Theme gần như chỉ là giao diện và file cài đặt. Không cần service riêng
- AI cần service vì có tiến trình Stockfish và tìm nước nền
- `worker.py` dính Qt (`QThread`). Nó đi với controller của AI. `EngineManager` ở lại service để [[phan-tich]] gọi lại, không kéo theo luồng giao diện
- Chưa tạo nhánh authentication. Sản phẩm đang là app offline

## Việc với code đang chạy

Đã chuyển hết code đang có, kể cả ván người, chơi với AI và phân tích. Không viết lại luật, không viết lại cách gọi Stockfish. `MainWindow` chỉ còn cửa sổ, intro, và việc chuyển màn. Ván người và ván AI nằm ở `feature/offline_play/session.py`. Phân tích nằm ở `feature/analysis/session.py`.

Không tạo `offline_play/human/`: hai chế độ dùng chung một bàn và một cột bên, chỉ khác ai được đi. Không tạo `settings/ai/`: đường dẫn engine vẫn là một trường trong `settings.json`, chọn khi app không tìm thấy file. Không tạo `multiplayer/` khi chưa có code.

Cây hiện tại:

```text
src/
  app/                   # MainWindow, màn đầu, chỗ xếp bàn và hai thanh người chơi
  chess/                 # BoardManager, bàn vẽ, phong cấp, màu, hình quân, biểu tượng
  data/                  # đọc ghi settings.json
  feature/
    offline_play/
      session.py         # ván người và ván AI
      time_control.py    # các mức thời gian
      player_bar.py      # tên, quân đã ăn, đồng hồ
      move_table.py      # bảng nước đi
      ai/                # Stockfish, luồng nền, các mức khó
    settings/
      theme/             # hộp cài giao diện
    analysis/            # dựng thế, hướng đi, cây nước
assets/                  # hình quân và biểu tượng, kèm giấy phép
```
