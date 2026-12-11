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

Không viết lại luật, không viết lại cách gọi Stockfish. Lần làm tính năng tiếp theo thì chuyển file sang cây mới, thay vì dồn thêm vào `MainWindow`.

Cây đích:

```text
src/
  chess/                 # BoardManager và trạng thái ván
  data/                  # đọc ghi settings, sau này ván và khai cuộc
  feature/
    offline_play/
      human/
      ai/                # controller + service
    settings/
      theme/
      ai/                # đường dẫn engine, threads, hash
    analysis/
    multiplayer/
```
