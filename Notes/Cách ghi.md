# Cách ghi

Mỗi việc đã làm chỉ viết vào hai chỗ: một dòng trong [[Nhật ký]], và đúng một file trong `Tính năng/`.

1. Thêm một mục ngày vào cuối `Nhật ký.md`. Một việc một dòng. Dòng đó trỏ tới file tính năng hoặc file quyết định.
2. Sửa file tính năng tại chỗ: `Trạng thái`, `Đã chốt`, `Còn lại`. Không mở file bài mới cho cùng một tính năng.
3. Lựa chọn khó, hoặc một cách làm không có sẵn trong thư viện, thì thêm một file trong `Quyết định/`. Ghi được vì sao, cách làm, và chỗ nào trong code. Mẫu là [[elo-duoi-1320]]. Việc này ghi ngay khi vừa làm xong, kể cả khi chưa được nhắc.
4. `Ý tưởng.md` chỉ giữ mong muốn sản phẩm. Không tick trạng thái ở đó.
5. Lỗi khó tìm thì ghi trong file quyết định đủ ba ý: thấy gì, vì sao, sửa thế nào. Đây là phần dễ quên nhất và đáng kể nhất khi báo cáo.
6. [[Tổng quan]] là cửa vào. Chỉ sửa khi thêm một phần mới, hoặc khi đường đi của một nước cờ trong code thay đổi. Không ghi trạng thái ở đó.
7. Không tạo thêm file trong `EXP/`. Bản cũ nằm ở `Lưu trữ/`. `Tham khảo/` chỉ để tài liệu người khác viết.

Mẫu một mục nhật ký:

```markdown
## 11/12/2026
- Tính năng / choi-ai: chọn quân và 8 mức khó, AI đi trên luồng nền
- Quyết định: [[kien-truc]] — xếp code theo tính năng
```

Mẫu đầu file tính năng:

```markdown
# Tên tính năng
Trạng thái: chưa làm | đang làm | đã chơi được
Người dùng làm được:
Code hiện tại:
Đã chốt:
-
Còn lại:
-
```

## Khi nào commit

Commit là một điểm lưu trên máy. Push là đưa các điểm lưu đó lên GitHub. Hai việc này tách nhau.

Commit khi đủ cả bốn điều:

1. Xong trọn một việc nói được bằng một câu, ví dụ "thêm đồng hồ cho hai người chơi". Đang làm dở thì chưa.
2. Chạy `.\.venv\Scripts\python.exe -m pytest` đạt hết.
3. Đã mở app và thử đúng chỗ vừa sửa.
4. Ghi chú của việc đó đã viết xong, và nằm chung trong commit đó.

Mỗi commit một chủ đề. Sửa lỗi và làm đẹp giao diện là hai commit, để khi hỏng thì biết quay lại chỗ nào.

Push khi đã tự dùng thử và thấy ổn, chậm nhất là cuối buổi làm. Máy hỏng hoặc cài lại thì phần chưa push là phần mất.

Lời commit viết theo mẫu `loại(phần): việc đã làm`, bằng tiếng Anh:

| Loại | Dùng khi |
|---|---|
| `feat` | thêm thứ người dùng thấy được |
| `fix` | sửa lỗi |
| `refactor` | sắp lại code, app chạy như cũ |
| `docs` | chỉ sửa ghi chú hoặc README |
| `test` | chỉ thêm hoặc sửa test |
| `chore` | việc lặt vặt như `.gitignore` |

Không sửa lại commit đã push. Lỡ sai thì viết thêm một commit sửa.
