# RealChess

Phần mềm chơi và phân tích cờ vua desktop viết bằng Python. Luật cờ và file cài đặt dùng chung. Mỗi tính năng nằm trong folder riêng.

![Một ván với bot](<Notes/Markdown images/giao-dien-sau.png>)

## Làm được gì

- Hai người chơi trên một máy, đủ luật, có đồng hồ và cộng giờ, nhập xuất FEN và PGN.
- Chơi với bot 25 mức, từ 250 đến 3200, có đồng hồ và đi lại.
- Phân tích bằng Stockfish ngay trên máy: tự dựng thế cờ, hoặc mở cả ván vừa đánh.
- Chấm điểm cả ván: đồ thị cơ hội thắng, accuracy hai bên, và tám loại nước từ Great tới Blunder. Mốc phân loại theo bảng chess.com công bố.
- Bốn màu bàn, bốn bộ quân, giao diện sáng và tối.

## Cấu trúc dự án

- `src/chess/`: luật cờ, bàn vẽ, phong cấp, màu và hình quân.
- `src/data/`: đọc ghi `settings.json`.
- `src/feature/offline_play/`: ván người và chơi với AI.
- `src/feature/analysis/`: dựng thế, hướng đi của engine, chấm điểm ván.
- `src/feature/settings/`: hộp cài giao diện.
- `src/app/`: cửa sổ chính và màn intro.
- `assets/`: hình quân cờ và biểu tượng.
- `tests/`: kiểm thử (`pytest`).
- `Notes/`: ghi chú quá trình làm. Bắt đầu từ `Notes/Tổng quan.md`.

## Cài đặt và chạy

Cần Windows và Python 3.12.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## Stockfish

Chơi với bot và phân tích cần Stockfish. File này nặng khoảng 100 MB nên không nằm trong repo. Hai người chơi với nhau thì không cần.

1. Tải bản Windows tại <https://stockfishchess.org/download/> và giải nén.
2. Đặt file `.exe` vào thư mục `stockfish/`, tên `stockfish-windows-x86-64-universal.exe`. Nếu để tên hoặc chỗ khác, app sẽ hỏi và cho chọn file ở lần đầu dùng tới.

Bản đang dùng khi phát triển là Stockfish 19, giấy phép GPLv3.

## Hình quân cờ

Bốn bộ quân lấy từ kho mã nguồn mở của Lichess. Tác giả và giấy phép nằm trong [assets/README.md](assets/README.md).

## Chạy kiểm thử

```powershell
.\.venv\Scripts\python.exe -m pytest
```
