# IELTS Reading Reader

Trang đọc hiểu IELTS tái sử dụng engine của `word-stories`, nối trực tiếp tới bộ từ điển `9.142` từ và audio Jon cache offline trên điện thoại (`joyfulsteps.github.io/english-words-dictionary/`).

## Mở dùng ngay trên máy tính

- **`index.html`** (Bản Public): `84` bài Reading không vướng bản quyền từ `reading-by-anti` (10 bài đầu đã có sẵn dịch tiếng Việt từng đoạn + nghĩa `Extra words`).
- **`local.html`** (Bản Local — đã đưa vào `.gitignore`, **không bao giờ đẩy lên GitHub**): gồm toàn bộ `84` bài Public + **`60` passage Cambridge IELTS 16–20** (Cam 19–20 có màn chắn cảnh báo riêng để tránh mở nhầm đề thi thử).
- Để tra được từ điển & audio trên máy tính, chỉ cần mở trực tiếp file `.html` (hoặc chạy server tĩnh ở thư mục `D:\English`, vd. `http://localhost:8790/reading-site/local.html`).

## Đưa bản Public lên GitHub Pages

1. Repo GitHub Pages: `JoyfulSteps/ielts-reading-reader` (nhánh `main`, thư mục gốc `/`).
2. Cập nhật sau khi thêm bài hoặc sửa dịch trong `text/`:
   ```powershell
   python _tools/build.py
   git add -A
   git status   # kiểm tra KHÔNG có local.html
   git commit -m "Update passages"
   git push
   ```
3. Mở trên điện thoại: `https://joyfulsteps.github.io/ielts-reading-reader/` và chọn **Add to Home Screen** (PWA hoạt động offline, dùng chung `data.js` và audio Jon của từ điển).

## Quy trình thêm bài hoặc thêm bản dịch tiếng Việt

1. Mở hoặc tạo file `.md` trong `text/` (vd. `text/R01-2.md`, hoặc bài tự nạp `text/C001.md`):
   ```markdown
   # Tiêu đề bài đọc
   <!-- group: Bài tự nạp | level: Medium -->

   Đoạn tiếng Anh thứ nhất...
   = Bản dịch tiếng Việt của đoạn thứ nhất (tùy chọn).

   Đoạn tiếng Anh thứ hai...
   = Bản dịch tiếng Việt của đoạn thứ hai.

   ## Extra words
   word | ipa | pos | nghĩa tiếng Việt ngắn gọn
   ```
2. Dựng lại cả 2 bản (`index.html` + `local.html`):
   ```powershell
   python _tools/build.py
   ```
3. Nếu đẩy bản Public mới lên GitHub Pages: `git add -A; git commit -m "Update passages"; git push`.

## Các tính năng chính

- **Tô màu 3 lớp từ + tần suất Zipf** (khớp chuẩn từ điển: `Phổ biến ≥ 4.0`, `Trung bình 3.0–3.99`, `Hiếm < 3.0`):
  - **Chữ thường:** từ `known` trong từ điển (chạm để tra; có nút `📌 Lưu nghĩa học thuật khác` khi nghĩa trong bài lệch với nghĩa duy nhất của từ điển).
  - **Xanh:** từ `new` trong `8.662` từ.
  - **Cam:** từ chưa có trong từ điển, tự động tính Zipf qua `wordfreq` (có nút `Ẩn tô Rare` để khỏi rối mắt bởi thuật ngữ hiếm).
- **3 chế độ đọc:** `Read` (tô màu đầy đủ) · `Clean` (ẩn màu tô để đọc trơn như đi thi) · `Review` (che từ `new` để tự nhớ).
- **Bảng lọc từ & Bộ sưu tập `⭐ W61+`:** xếp từ chưa có theo Zipf giảm dần, có nút `✓ Chọn Common + Mid`, xuất **TSV / JSON** (gồm 2 tab: `W61+` và `Nghĩa học thuật khác`).
- **📋 Dán bài tự do (Paste & Read):** dán bất kỳ bài tiếng Anh nào để tô màu 3 lớp, tra từ `data.js` + audio Jon và lưu vào `W61+` ngay trên trình duyệt.
