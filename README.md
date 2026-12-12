# RealChess

Phần mềm chơi và phân tích cờ vua desktop viết bằng Python. Luật cờ và file cài đặt dùng chung. Mỗi tính năng nằm trong folder riêng.

## Cấu trúc dự án

- `src/chess/`: luật cờ, bàn vẽ, phong cấp.
- `src/data/`: đọc ghi `settings.json`.
- `src/feature/offline_play/`: ván người và chơi với AI.
- `src/feature/analysis/`: dựng thế và hướng đi của engine.
- `src/feature/settings/`: hộp cài giao diện.
- `src/app/`: cửa sổ chính và màn intro.
- `tests/`: kiểm thử (`pytest`).

## Cài đặt và chạy

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

## Chạy kiểm thử

```powershell
pytest
```
