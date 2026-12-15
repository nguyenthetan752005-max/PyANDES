# Nhận xét & Đề xuất Cải thiện Giao diện PyAndes (UI/UX Review)

> **Ngày đánh giá:** 15/12/2026  
> **Phạm vi:** Màn hình làm bài chính (`MainWindow`) — đối chiếu trực tiếp từ ảnh chụp giao diện bài *Định lý Pytago — Tính cạnh huyền tam giác vuông* và mã nguồn `PyANDES/pyandes/ui/`.

---

## 1. Nhận định chung: Giao diện có quá nhiều chữ cùng xuất hiện không?

**Kết luận: CÓ — đặc biệt ở trạng thái mới mở bài (cold start).**

Về mặt kiến trúc bố cục, giao diện chia 2 nửa (Trái: Đề bài + Canvas vẽ hình; Phải: Tab Phương trình/Biến số/Kỹ năng + Gia sư) là **hợp lý, sáng sủa và dễ định hướng**. Tuy nhiên, người học dễ bị **quá tải thị giác (cognitive overload)** ngay giây đầu tiên vì:

1. **5 vùng khác nhau cùng phát văn bản đồng thời** (Top Bar, Khung Đề bài, Giữa Canvas, Khung Phương trình, Khung Chat Gia sư + Status Bar).
2. **Trùng lặp thông tin (redundancy):** Cùng một thông tin (tên bài, gợi ý phương pháp, cách dùng nút hỏi) được nhắc lại 2 lần ở hai nơi sát nhau.
3. **Văn bản mồi (placeholder) chưa thích ứng ngữ cảnh môn học:** Bài Toán Hình học không có vectơ nhưng vẫn hiện chữ nhắc vẽ vectơ lực và đếm `0/0 vectơ`.

---

## 2. Chi tiết các vấn đề hiện tại (kèm vị trí trong mã nguồn)

### Vấn đề 1 — Lặp tiêu đề bài & chữ bị cắt lửng trên Top Bar
- **Hiện tượng trên UI:**
  - Góc trái Top Bar hiển thị `Định lý Pytago – Tính cạnh huyền ta` (bị cắt cụt giữa chữ `"tam"`, không có dấu `…`).
  - Ngay bên dưới ~20px, trong khung Đề bài lại in đậm tiêu đề đầy đủ: `Định lý Pytago — Tính cạnh huyền tam giác vuông [Hình học • Cơ bản]`.
- **Nguyên nhân trong code:**
  - `PyANDES/pyandes/ui/main_window.py` (dòng `144–147`): `self.code_badge` đặt `setMaximumWidth(300)` nhưng dùng `QLabel` thường (không elide bằng `QFontMetrics.elidedText`), đồng thời gán cả tên bài dài thay vì mã bài hoặc chủ đề ngắn.
- **Tác động:** Tốn diện tích ngang của Top Bar, tạo cảm giác lỗi hiển thị và lặp chữ vô ích.

---

### Vấn đề 2 — Khung Gia sư tự bắn 2 bong bóng dài ngay khi chưa thao tác
- **Hiện tượng trên UI:**
  - Học sinh vừa mở bài, chưa gõ gì nhưng khung `Gia sư PyAndes` đã hiện sẵn **2 tin nhắn nối tiếp (4–5 dòng chữ)**:
    1. *"Áp dụng định lý Pytago để tính cạnh huyền của tam giác vuông."* → Lặp lại nội dung đề bài và vô tình chỉ luôn hướng giải ngay từ giây 0.
    2. *"Chào bạn! Trước khi bắt đầu, bạn đã hiểu đề bài đang yêu cầu tìm đại lượng c (cm) và hướng thực hiện chưa? Nếu còn vướng chỗ nào (đề bài, ý nghĩa ký hiệu hay cách lập phương trình), hãy chọn gợi ý bên dưới hoặc hỏi trực tiếp nhé."* → Quá dài, giải thích lại chính 3 nút chip nằm ngay bên dưới.
- **Nguyên nhân trong code:**
  - `PyANDES/pyandes/ui/main_window.py` (dòng `853–860`): Gọi `self.tutor_panel.reset(..., self._problem.get_intro(lang))` (sinh bong bóng 1 từ `intro` của bài toán), rồi lập tức gọi tiếp `self.tutor.onboarding_prompt()` và `self.tutor_panel.say(...)` (sinh bong bóng 2).
- **Tác động:** Chiếm gần kín vùng lịch sử chat, khiến học sinh ngại đọc (hiệu ứng "bức tường chữ" — *wall of text*).

---

### Vấn đề 3 — Thanh Top Bar ôm quá nhiều cụm chữ trạng thái nối liền nhau
- **Hiện tượng trên UI:**
  - Nửa phải Top Bar hiển thị một chuỗi chữ xám dài nối đuôi nhau:
    `0/1 phương trình đã kiểm tra · đã vẽ 0/0 vectơ  ⏱ Thời gian: 00:16  Toán  [Bài tập] [Suy luận] [⚙]`
  - Với bài Toán không yêu cầu vẽ vectơ, cụm `đã vẽ 0/0 vectơ` hoàn toàn dư thừa.
- **Nguyên nhân trong code:**
  - `PyANDES/pyandes/ui/main_window.py` (dòng `200–216`, `918–946`): `progress_label`, `timer_caption`, `timer_label`, `subject_badge` cùng dùng style `"Muted"` đặt cạnh nhau không có vách ngăn/pill, và luôn dùng chung chuỗi `status.progress` có cả phần vectơ dù `vec_total == 0`.
- **Tác động:** Khó quét mắt nhanh để tách biệt *Tiến độ*, *Đồng hồ* và *Môn học*.

---

### Vấn đề 4 — Placeholder sai ngữ cảnh môn học & vô tình lộ đáp án
- **Hiện tượng trên UI:**
  1. **Giữa vùng Canvas trắng:** Hiện dòng chữ nghiêng cỡ lớn *"Kéo vectơ lực vào đây để bắt đầu"*, trong khi bài đang mở là **Toán — Hình học** (thanh công cụ bên trái thậm chí đã ẩn nút Vectơ theo `SubjectProfile`).
  2. **Ô nhập phương trình số 1:** Hiện placeholder `vd: c^2 = a^2 + b^2 (dùng ^2 cho bình phương, sqrt() cho căn)` — vừa dài vừa **trùng khớp 100% với phương trình đáp án** của bài Pytago hiện tại.
- **Nguyên nhân trong code:**
  - `PyANDES/pyandes/ui/canvas/view.py` (dòng `121`): `CanvasScene.drawForeground` hardcode khóa `tr("canvas.empty_hint")` mà chưa đọc `SubjectProfile` hoặc kiểm tra xem bài có `vector_specs` hay không.
  - `PyANDES/pyandes/data/i18n/vi.json` (`panel.equations.placeholder_math`): Lấy ví dụ mặc định là `c^2 = a^2 + b^2`.
- **Tác động:** Gây mâu thuẫn nhận thức cho người học (tưởng phải đi tìm công cụ kéo vectơ lực trong bài Toán) và làm mất tính thử thách của bài Pytago.

---

### Vấn đề 5 — Cột bên phải dày đặc ô nhập liệu và chồng 4 tầng điều khiển ở đáy
- **Hiện tượng trên UI:**
  - **Khung Phương trình (phía trên):** Mở sẵn **4 dòng trống** kèm 8 nút tròn/vuông (`?` và `✕`) dù bài chỉ cần `1` phương trình.
  - **Đáy khung Gia sư (phía dưới):** Xếp chồng 4 hàng điều khiển sát nhau:
    1. Hàng 3 nút chip (`Chưa hiểu đề bài` | `Ý nghĩa các biến` | `Bắt đầu thế nào?`)
    2. Ô chat (`Hỏi Gia sư về đề bài, ý nghĩa biến, cách làm...`) + nút `Hỏi`
    3. Ô nhập đáp số cuối (`c = [ Nhập đáp số... ] cm`)
    4. Hàng nút hành động (`Kiểm tra` + `💡 ? Gợi ý`)
- **Nguyên nhân trong code:**
  - `PyANDES/pyandes/ui/main_window.py` (dòng `852`): Luôn gọi `self.eq_panel.reset_lines(4)`.
  - `PyANDES/pyandes/ui/panels.py` (dòng `751–810`): Đặt cả cụm Hỏi đáp Socratic lẫn cụm Nộp đáp số/Kiểm tra chung vào phần đáy của `TutorPanel`.
- **Tác động:** Hai ô `QLineEdit` (ô Hỏi Gia sư và ô Nhập đáp số) nằm ngay sát trên–dưới nhau dễ gây nhầm lẫn thao tác; luồng làm bài bị đứt quãng (*Phương trình ở trên cùng → nhảy qua khung Chat Gia sư → điền Đáp số ở dưới cùng*).

---

### Vấn đề 6 — Nhiễu nhỏ ở Thanh trạng thái đáy (Status Bar)
- **Hiện tượng trên UI:**
  - Luôn hiện `Công cụ: Chọn / Di chuyển` ở góc trái và `Tọa độ ô lưới: x=156, y=-17` ở góc phải ngay cả khi người học đang gõ phương trình hoặc làm bài không dùng lưới tọa độ.
- **Tác động:** Thêm 2 cụm chữ ngoại vi không mang lại giá trị khi không vẽ trục tọa độ.

---

## 3. Đề xuất giải pháp cải thiện (Sắp xếp theo thứ tự ưu tiên)

### Ưu tiên cao (Sửa nhanh, giảm ngay ~35–40% chữ thừa)

1. **Thu gọn Top Bar:**
   - Bỏ tiêu đề dài của bài trên Top Bar (vì khung Đề bài ngay dưới đã hiển thị rõ); thay `code_badge` bằng badge ngắn gọn: `[Toán • Hình học]` hoặc mã bài (`MATH-PYT-01`). Nếu giữ tiêu đề thì bắt buộc dùng `elidedText(..., Qt.TextElideMode.ElideRight)`.
   - Khi `vec_total == 0` (bài không yêu cầu vẽ vectơ), đổi chuỗi tiến độ sang dạng ngắn: `Phương trình: 0/1` (ẩn hoàn toàn `· đã vẽ 0/0 vectơ`).
   - Rút gọn đồng hồ từ `⏱ Thời gian: 00:16` thành `⏱ 00:16`.

2. **Gộp 2 tin nhắn chào của Gia sư thành 1 câu ngắn gọn (1 dòng):**
   - Bỏ việc tự in `problem.intro` thành một bong bóng riêng nếu nó trùng ý đề bài/lộ phương pháp.
   - Rút gọn câu chào Socratic còn 1 dòng thân thiện, ví dụ:
     > *"Chào bạn! Hãy lập phương trình ở khung trên, hoặc chọn một gợi ý nhanh bên dưới nếu cần hỗ trợ."*

3. **Đồng bộ Placeholder theo ngữ cảnh (`SubjectProfile` & dữ liệu bài toán):**
   - Thêm thuộc tính `canvas_empty_hint_key` vào `SubjectProfile` (`core/subject_profile.py`):
     - Vật lý (có vectơ): *"Chọn công cụ Vectơ ở thanh trái để vẽ sơ đồ lực"*
     - Toán / Hóa / bài không có vectơ: *"Vùng vẽ hình & ghi chú nháp (tùy chọn)"* (hoặc giảm cỡ chữ xuống `12pt`, màu nhạt hơn `#CBD5E1`).
   - Đổi `panel.equations.placeholder_math` thành ví dụ trung tính không trùng bài học, ngắn gọn hơn: `Nhập phương trình (vd: 2*x + 1 = 5)` và chuyển hướng dẫn cú pháp `^2`, `sqrt()` vào tooltip của nút `?` hoặc một icon `(i)` nhỏ cạnh nút `+ Phương trình`.

### Ưu tiên trung bình (Tối ưu mật độ & phân cấp thị giác)

4. **Giảm số dòng phương trình khởi tạo mặc định:**
   - Khởi tạo mặc định **2 dòng** (hoặc `max(2, số_phương_trình_cần_thiết)` giới hạn tối đa 3) thay vì cố định 4 dòng.
   - Chỉ hiển thị rõ nút `✕` khi dòng có chữ hoặc khi di chuột qua dòng đó.

5. **Tách bạch vùng "Nộp đáp số & Kiểm tra" với vùng "Trò chuyện Gia sư":**
   - **Phương án A (Ít sửa code nhất):** Đóng khung vùng `c = [ Nhập đáp số... ] cm` + nút `Kiểm tra` bằng nền/viền phân tách rõ (ví dụ nền `#F1F5F9` hoặc tiêu đề nhỏ `ĐÁP SỐ CUỐI`), tách hẳn khỏi thanh `Hỏi Gia sư...`.
   - **Phương án B (Tối ưu luồng thao tác nhất):** Đưa dòng `Đáp số: c = [ ... ] cm` lên nằm ngay dưới khung **Phương trình** (trong vùng làm bài phía trên), giữ nút `Kiểm tra` và `? Gợi ý` cố định ở thanh hành động. Khi đó luồng mắt đi tự nhiên một chiều:
     **Đọc đề → Lập phương trình → Điền đáp số & Kiểm tra → Xem phản hồi / Hỏi Gia sư ở khung dưới.**

### Ưu tiên thấp (Tinh chỉnh hoàn thiện)

6. **Làm sạch Status Bar đáy:**
   - Chỉ hiển thị tọa độ `x, y` khi trên Canvas đã đặt **Hệ trục tọa độ (`AxesItem`)** hoặc khi con trỏ đang ở chế độ công cụ vẽ hình/vectơ (không phải `Select`).

---

## 4. Bảng tóm tắt Trước & Sau khi tối ưu

| Vị trí | Hiện tại | Sau khi tối ưu |
|---|---|---|
| **Top Bar (trái)** | `Định lý Pytago – Tính cạnh huyền ta` (cắt cụt) | Badge gọn: `Toán · Cơ bản` · `Chế độ: Thủ công` |
| **Top Bar (phải)** | `0/1 phương trình đã kiểm tra · đã vẽ 0/0 vectơ ⏱ Thời gian: 00:16 Toán` | `Phương trình: 0/1` · `⏱ 00:16` |
| **Giữa Canvas (bài Toán)** | *"Kéo vectơ lực vào đây để bắt đầu"* (`14pt`) | *"Vùng vẽ hình / sơ đồ nháp (tùy chọn)"* (`12pt`, nhạt) |
| **Khung Phương trình** | 4 dòng trống + placeholder dài lộ `c^2 = a^2 + b^2` | 2 dòng khởi tạo + placeholder trung tính ngắn gọn |
| **Khung Chat Gia sư** | 2 bong bóng liên tiếp (5 dòng chữ) ngay khi mở bài | 1 bong bóng chào ngắn (1 dòng) + 3 chip hỏi nhanh |
| **Status Bar** | Luôn hiện `Tọa độ ô lưới: x=..., y=...` | Chỉ hiện tọa độ khi đang dùng công cụ vẽ / có hệ trục |

