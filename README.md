# PyANDES — Phần mềm Gia sư Hỗ trợ Giải Bài tập Vật lý

**PyANDES** là phần mềm gia sư thông minh (Intelligent Tutoring System) hỗ trợ giải bài tập Vật lý theo từng bước, tái thiết kế theo kiến trúc **Andes Physics Tutor** (VanLehn et al.) trên nền tảng **Python + PyQt6 + CLIPSpy + SymPy**.

![PyANDES Workbench (Tiếng Việt)](pyandes/preview.png)

## Tính năng nổi bật

- **Hệ chuyên gia suy luận Vật lý thực thụ (`CLIPSpy` + `SymPy` + Thứ nguyên SI):**
  - **Cơ sở tri thức tách biệt (`pyandes/kb/`):** luật IF–THEN Cơ học viết bằng CLIPS (`templates.clp`, `mechanics.clp`) tách rời hoàn toàn khỏi file đề bài JSON; bộ suy diễn [`ClipsInferenceEngine`](pyandes/engine/inference.py) tự xây dựng **Đồ thị lời giải (`SolutionGraph`)** gồm danh sách vectơ, hệ phương trình chuẩn, vết luật đã kích hoạt và đáp số suy diễn.
  - **Đại số ký hiệu (`SymPy`):** [`engine/algebra.py`](pyandes/engine/algebra.py) chấp nhận mọi phép biến đổi đại số tương đương và viết gộp nhiều bước (vd `a = (F - mu*m*g)/m`), đồng thời tự chẩn đoán lỗi sai dấu (`+`/`−`), lỗi lượng giác (`sin` ↔ `cos`) và đồng nhất thức tầm thường.
  - **Kiểm tra đơn vị & thứ nguyên SI (`core/units.py`):** phân tích thứ nguyên $[M, L, T]$ trên cây biểu thức phương trình (bắt lỗi cộng/bằng khác thứ nguyên như `F = m + a`, lỗi đối số lượng giác có thứ nguyên) và tự quy đổi đơn vị ở ô đáp số (vd `500 cm/s^2` → `5 m/s²`).
  - **Hộp thoại *Suy luận* (`ExpertTraceDialog`):** trực quan hóa sự kiện đầu vào, chuỗi luật CLIPSpy đã kích hoạt, hệ phương trình chuẩn và bộ kiểm thử nhanh biểu thức SymPy.
- **Giao diện Workbench trực quan & tối giản (PyQt6):**
  - **Canvas vẽ sơ đồ lực (FBD) đầy đủ thao tác:** vẽ và **đổi kích thước trực tiếp sau khi vẽ** cho mọi đối tượng (Vectơ kéo đầu/ngọn, Hình chữ nhật/Elip 4 chốt góc, Đoạn thẳng 2 chốt mút, Phương trình & Chú thích kéo đổi cỡ chữ), hệ trục $Oxy$ chuẩn chữ `+` có nút xoay/đổi cỡ **`↻`** tách ngoài mũi tên, hỗ trợ vectơ trục $z$ vuông góc màn hình (**`⊙` $+z$ / `⊗` $-z$**), nhãn vectơ có nền mờ chống đè nét và kéo tay tự do.
  - **Hoàn tác / Làm lại (`QUndoStack`), Zoom nổi & điều khiển nhanh:** nút Undo/Redo (`Ctrl+Z`/`Ctrl+Y`), Xoá chọn (`Delete`), Xoá sạch bảng vẽ (hoàn tác được), bật/tắt lưới, thanh `ZoomControlBar` nổi (`−`, slider, `%`, `+`, `Vừa khung`, `100%`), pan bằng chuột giữa, bấm khoảng trống / `Esc` để bỏ chọn, menu chuột phải ngữ cảnh.
  - **Cột phải 2 tầng gọn thoáng:** nửa trên là cụm Tab (**`Phương trình` | `Biến số` | `Kỹ năng`**), nửa dưới là khung **`Gia sư PyAndes`** rộng rãi cùng ô nhập đáp số và nút **`Kiểm tra` / `? Gợi ý`**.
- **2 chế độ chấm bài & bảo vệ trải nghiệm học tập:**
  - Mặc định **Chấm khi bấm Kiểm tra (Thủ công)**; tùy chọn **Chấm tức thời từng bước (chuẩn Andes)** trong hộp thoại Cài đặt (⚙️).
  - **Gợi ý 3 mức độ có giới hạn sạch:** tự dừng khi hết gợi ý của bước hiện tại (hoặc khi bài đã đúng 100%), không spam và không trừ điểm kỹ năng lặp.
  - **Chống chấm trùng lặp đầu vào (`WorkspaceSnapshot.fingerprint()`):** bấm `Kiểm tra` lặp lại khi chưa chỉnh sửa sẽ không tăng lượt giả, không cộng/trừ ảo điểm kỹ năng và không ghi rác vào SQLite.
- **Đa ngôn ngữ Anh – Việt tức thời (`vi` ↔ `en`):**
  - Hot-switch 100% giao diện, đề bài, phản hồi gia sư và nút chuẩn Qt (`QtBuiltinTranslator`) qua từ điển JSON (`pyandes/data/i18n/vi.json`, `en.json`).
- **Bộ bài tập mở JSON, Trình biên soạn & Lịch sử SQLite:**
  - 4 bài mẫu song ngữ (`fma`, `incline`, `vec1ay`, `newton_friction` — trong đó `newton_friction` suy diễn 100% từ CLIPSpy+SymPy không hardcode mẫu phương trình), trình soạn bài JSON tích hợp kiểm tra hợp lệ, và lưu lịch sử học tập bằng **SQLite**.

![PyANDES Workbench (English)](pyandes/preview_en.png)

## Cài đặt & Chạy ứng dụng

```powershell
pip install -r requirements.txt
python -m pyandes.main
```

## Chạy kiểm thử tự động

```powershell
python -m pytest pyandes/tests -v
```

*(Hiện có **27 test tự động** kiểm chứng suy diễn CLIPSpy, tương đương đại số SymPy, phân tích thứ nguyên & quy đổi đơn vị SI, chống spam gợi ý/kiểm tra trùng, lưu trữ JSON/SQLite, giao diện PyQt6 headless và rào chắn kiến trúc SOLID.)*

## Cấu trúc thư mục

```text
pyandes/
├── main.py                      # Điểm khởi chạy ứng dụng (PyQt6 Fusion + ExpertTutorService)
├── core/                        # Schemas (QuantityKind chuẩn EN, fingerprint), ITutorService & IInspectableTutor, i18n, SI units, catalog
├── kb/                          # Cơ sở tri thức CLIPS 100% thuần tiếng Anh + khóa i18n (templates.clp, mechanics.clp — tự nạp mọi *.clp)
├── engine/                      # Bộ suy diễn CLIPSpy (inference.py), SolutionGraph (dịch động VI/EN), đại số SymPy (algebra.py)
├── tutor/                       # BaseTutorService (Template Method & StudentModel), LocalTutorService, ExpertTutorService (ngang hàng LSP)
├── storage/                     # Kho bài tập JSON, lịch sử SQLite, lưu cấu hình settings.json
├── ui/
│   ├── main_window.py           # Cửa sổ chính Workbench
│   ├── canvas/                  # Gói bảng vẽ FBD (base, physics_items, diagram_items, view)
│   ├── dialogs/                 # Gói 8 hộp thoại tách riêng theo SRP (options, properties, catalog, browser, author, history, expert_trace)
│   ├── panels.py                # Cột phải 2 tầng (Tab Phương trình | Biến số | Kỹ năng + Gia sư)
│   └── commands.py / zoom_bar.py / icons.py / theme.py / qt_translator.py
├── data/
│   ├── i18n/                    # Từ điển đa ngôn ngữ vi.json / en.json (gồm cả chuỗi KB & Tutor, 100% khớp khóa)
│   └── problems/                # Bộ bài tập mẫu JSON song ngữ (fma, incline, vec1ay, newton_friction)
└── tests/                       # 27 kiểm thử tự động (expert engine, units, tutor/storage, UI workbench, SOLID architecture)
```

## Ánh xạ kiến trúc Andes gốc → PyANDES

PyANDES giữ nguyên tinh thần kiến trúc hệ chuyên gia của **Andes Physics Tutor** nhưng thay thế toàn bộ chuỗi công nghệ cũ (Common Lisp + C++ + Dojo + MySQL) bằng hệ sinh thái Python hiện đại:

| Thành phần trong Andes gốc | Ánh xạ sang PyANDES |
|---|---|
| `KB/*.cl` + `Knowledge/Ontology.cl` (Luật & Bản thể luận Lisp) | `pyandes/kb/templates.clp`, `mechanics.clp` (CLIPS) + `pyandes/core/schemas.py` |
| `SGG/GraphGenerator.cl`, `Knowledge/BubbleGraph.cl` (Sinh đồ thị lời giải) | `pyandes/engine/inference.py` (`ClipsInferenceEngine`) → `solution_graph.py` (`SolutionGraph`) |
| `Algebra/src/*` (C++ Solver) + `Help/interpret-equation.cl` | `pyandes/engine/algebra.py` (**SymPy**) + `pyandes/core/units.py` (Thứ nguyên & đơn vị SI) |
| `Help/API.cl`, `web-UI/andes/andes3.smd` (Giao thức UI ↔ Tutor) | `pyandes/core/protocol.py` (`ITutorService`, `TutorResponse`, `HintResponse`) |
| `Help/IEA.cl`, `grade.cl`, `NextStepHelp.cl`, `model.cl` (Gia sư & Gợi ý) | `pyandes/tutor/service.py` (`LocalTutorService`, `StudentModel`) & `expert_service.py` (`ExpertTutorService`) |
| `web-UI/` (Dojo/HTML) & `fbd-tcp.exe` (Workbench vẽ FBD) | `pyandes/ui/` (**PyQt6**: `main_window.py`, `canvas.py`, `panels.py`, `dialogs.py`, `zoom_bar.py`) |
| `problems/*.prb` + `Help/database.cl` (Đề đóng & MySQL) | `pyandes/data/problems/*.json` (JSON mở song ngữ) + `pyandes/storage/history_repo.py` (**SQLite**) |

> Xem bảng ánh xạ chi tiết từng tệp nguồn, sơ đồ kiến trúc đối chiếu và hướng phát triển tại **[`docs/ANDES_MAPPING.md`](docs/ANDES_MAPPING.md)**.

---

# Chạy Andes gốc — bản WEB (Lisp server + web-UI)

**Kết quả đã kiểm chứng:** dựng được **server + web-UI** (biên dịch sạch, build solver,
JSON-RPC chạy); riêng `open-problem` **còn lỗi** — xem "Troubleshooting".

**Environment đã thử:** WSL2 **Ubuntu 26.04**, `SBCL 2.6.0`, `g++ 15.2`,
`make 4.4.1`, `mysql 8.4.13`.
Ghi chú: `Ubuntu` là **tên distro WSL** của bạn (kiểm tra `wsl -l -v`); `/mnt/d`
giả định ổ D của Windows được mount (mặc định của WSL); thay `tan` bằng user WSL.

## 0. Toolchain (trong Ubuntu/WSL)
```bash
sudo apt update
sudo apt install -y build-essential sbcl unzip curl mysql-server libmysqlclient-dev
```

## 1. Lấy mã nguồn (nhánh stable)
```bash
cd ~
# Cách A — từ GitHub (cần mạng):
git clone -b stable https://github.com/bvds/andes.git andes-stable

# Cách B — dùng zip cục bộ (offline):
# unzip -q /mnt/d/ANDES/references/archives/bvds_andes_stable.zip   # -> ~/andes-stable
```
> Nhánh `stable` **có sẵn trên GitHub** (`git clone -b stable ...`). Repo còn nhiều
> nhánh khác: `master`, `stable-with-logging`, `ubuntu-help-server`, `Andes2`...
> (xem https://api.github.com/repos/bvds/andes/branches). Zip cục bộ chỉ để dùng offline.

## 2. Đưa bộ đề `.prb` vào `solutions/` (+ ảnh đề)
```bash
mkdir -p ~/andes-stable/solutions
cp /mnt/d/ANDES/references/problems/Andes1311/Problems/*.prb ~/andes-stable/solutions/

# Ảnh đề bài: client đọc từ images/ (vd Graphic "amp1.gif" -> /images/amp1.gif).
# Repo stable đã có nhiều ảnh; copy thêm từ bộ đề cho chắc:
cp /mnt/d/ANDES/references/problems/Andes1311/Problems/*.gif ~/andes-stable/images/ 2>/dev/null || true
cp /mnt/d/ANDES/references/problems/Andes1311/Problems/*.jpg ~/andes-stable/images/ 2>/dev/null || true
```
> `.prb` chứa **đề + đồ thị lời giải**, đọc từ `solutions/`.
> ⚠️ **Đừng** copy `references\problems\Andes1311\KB\*.tsv` vào `andes-stable/KB/`
> — đó là dữ liệu DB (features/principles/scalars), **khác** `KB/*.cl` (mã Lisp) của repo.
> Repo `problems/` (định nghĩa đề) có bản quyền, không có.

## 3. Stub hệ `problems` (vì thiếu repo gốc)
Tạo `~/andes-stable/problems/problems.asd`:
```lisp
;;;; -*- Lisp -*-
(in-package :cl-user)
(defpackage :problems-asd (:use :cl :asdf))
(in-package :problems-asd)
(defsystem :problems :name "problems" :components ())
```

## 4. Quicklisp
```bash
cd ~
curl -O https://beta.quicklisp.org/quicklisp.lisp
sbcl --noinform --disable-debugger --load quicklisp.lisp \
     --eval '(quicklisp-quickstart:install)' --quit
```

## 5. Vá 1 dòng cho SBCL mới
Trong `~/andes-stable/Help/model.cl`, thêm **ngay trước** dòng `(use-package :andes-database)`:
```lisp
(shadowing-import (find-symbol "CREATE" :andes-database))
```
> Lý do: SBCL ≥ 2.x export `SB-EXT:CREATE` → xung đột tên với `ANDES-DATABASE:CREATE`.

## 6. Build solver C++
```bash
cd ~/andes-stable/Algebra/src
make executable        # -> ../../solver-program và ../../libSolver.so
```
> **Vì sao không nên dùng `make install-solver` ở thư mục gốc:** bản thân target
> `install-solver` **không sai**; lỗi là **Makefile gốc bị parse lỗi** — mục
> `configure-httpd` (dòng ~35–38) dùng **8 space thay vì TAB**, mà GNU make parse
> **toàn bộ** Makefile trước khi chạy bất kỳ target nào.
> Sửa 3 dòng đó thành TAB rồi mới dùng make ở root:
> ```bash
> sed -i -E 's/^[[:space:]]+a2enmod/\ta2enmod/' ~/andes-stable/Makefile
> ```

## 7. Chạy help server (chế độ KHÔNG cần DB)
Dùng file sẵn có **`scripts\start_server.lisp`** (đã tự dò `$HOME`):
```bash
cp /mnt/d/ANDES/scripts/start_server.lisp ~/start_server.lisp
sbcl --noinform --disable-debugger --script ~/start_server.lisp
```
> `*skip-db*` bỏ qua MySQL. Bỏ dòng đó nếu đã cấu hình DB đúng (xem "Còn thiếu").

## 8. Phục vụ web-UI (static + proxy tới 8080)
Cần **Dojo 1.12** (zip stable không kèm):
```bash
cd /tmp
curl -sL -O https://download.dojotoolkit.org/release-1.12.2/dojo-release-1.12.2.zip
unzip -q -o dojo-release-1.12.2.zip
cp -r dojo-release-1.12.2/{dojo,dijit,dojox} ~/andes-stable/web-UI/
```
Dùng file sẵn có **`scripts\serve_andes.py`** (bind `127.0.0.1`, dùng `ThreadingTCPServer`
để UI không bị treo khi help server chậm):
```bash
cp /mnt/d/ANDES/scripts/serve_andes.py ~/serve_andes.py
python3 ~/serve_andes.py     # web-UI=~/andes-stable/web-UI, upstream=8080, port=8000
```
> Tham số tuỳ chọn: `serve_andes.py [webui_dir] [upstream] [port]`.

## 9. Mở giao diện (từ Windows)
- **http://localhost:8000/login.html** — nhập section / user / problem (vd `s2e`, `kt1a`, `vec1ay`) — gọn nhất
- hoặc thẳng: **http://localhost:8000/index.html?u=joe1&p=s2e&s=54321**
  (thiếu `s` sẽ mặc định `1234`)

Dừng:
```powershell
wsl -d Ubuntu -u root -- pkill -f sbcl
wsl -d Ubuntu -u root -- pkill -f serve_andes.py
```

---

# Chạy Andes desktop 2011 (trong máy ảo)

App 2011 **tự chứa** (workbench + help + solver), không cần server:
- `fbd-tcp.exe` = Andes Physics Workbench (giao diện vẽ)
- `Helpsys.dxl` (13.5 MB) = Help System (ảnh Allegro Lisp)
- `solver.dll` = bộ giải; kèm `Problems\`, `KB\`, `Review\`

**Chỉ cần copy 1 file** vào VM:
```
D:\ANDES\references\installer\Andes1311.exe   (26.5 MB)
```
→ chạy trong VM → tự giải nén → `Setup.exe` → mở Andes từ Start menu.

- Bản **32-bit**; `AndesLicense.txt` (đi kèm installer) ghi **2004** →
  hợp với **Win10 x32 / Windows XP / 7 32-bit**.
- Có sẵn: VMware Workstation 17 + `Win10_21H2_English_x32.iso` (thiếu ISO XP/7).
- **Không cần** copy cả `D:\ANDES` (724 MB) — `source/`, `workbench/`, `archives/` là của bản web.

---

# Trạng thái: chạy được gì / còn thiếu gì

| Hạng mục | Trạng thái |
|---|---|
| Web-UI + server trên WSL | ✅ Chạy, mở được ở `http://localhost:8000` |
| Nạp hệ lõi `:andes` (SGG/KB) | ✅ Biên dịch sạch |
| Nạp `:andes-help` | ✅ Biên dịch sạch (sau patch bước 5) |
| Build solver C++ | ✅ `solver-program` + `libSolver.so` |
| Help server + JSON-RPC | ✅ (Hunchentoot, port 8080) |
| `open-problem` (mở đề + chạy solver) | ⚠️ Nạp `.prb`, chạy solver, dựng đồ thị → **lỗi `TYPE-ERROR: NIL not CONS`** |
| PyANDES (PyQt6 + CLIPSpy + SymPy) | ✅ Chạy ngay (`python -m pyandes.main`), 27/27 test pass |
| Andes desktop 2011 | ⚠️ **Chưa kiểm chứng** (mới xác nhận installer tự chứa) |

## Còn thiếu / cần xử lý
1. **Repo `problems/` (định nghĩa đề) — KHÔNG công khai, có bản quyền.**
   Là nguyên nhân chính của lỗi `open-problem`. Muốn đủ: xin SSH qua `help@andestutor.org`.
   `.prb` có **đề + đồ thị lời giải**, nhưng thiếu **metadata KB** (phrases/keywords/entry-tests).
2. **MySQL 8.4 không tương thích schema 2011** — `create_REVIEWED_PROBLEMS.sql`
   lỗi foreign key. Nên dùng **MariaDB / MySQL cũ**, hoặc chạy `*skip-db*` (mất log học sinh).
3. **Apache + cấu hình web-UI đầy đủ** — hiện dùng proxy Python thay cho Apache.
4. Nhánh `stable` **vẫn có trên GitHub** (`git clone -b stable`); zip cục bộ chỉ là bản offline.
5. Cảnh báo: **đừng nhầm** `docs.andes.app` / `CURENT/andes` (thư viện hệ thống điện) với Andes gia sư Vật lý.

---

# Troubleshooting

**`open-problem` trả `TYPE-ERROR: NIL is not of type CONS` (tại `SG-PSMG->SYSENTS`)**
- Kiểm tra `~/andes-stable/solutions/` có `.prb` (vd `KT1A.prb`); nếu rỗng → làm lại bước 2.
- Dùng đúng tên problem như gợi ý trong `web-UI/login.html` (`s2e`, `kt1a`, `vec1ay`...).
- Xem log Hunchentoot: `~/andes-stable/help-server.log`.
- Thử trong SBCL: nạp `:andes` rồi gọi `(test-load-prbs)` (định nghĩa ở `KB/makeprob.cl:355`)
  để kiểm tra việc nạp đề.
- Nguyên nhân gốc: **thiếu repo `problems/`** → vài trường KB là NIL. Chưa có repo thì khó tránh.

**Trang web trắng / không load**
- F12 → Console xem lỗi JS; kiểm tra đã copy `dojo/dojo.js` (bước 8).
- Kiểm tra proxy:
  `curl -s -X POST -H 'Content-Type: application/json' --data '{}' http://localhost:8000/andes-help`

**MySQL lỗi khi tạo schema**
- Dùng **MariaDB / MySQL cũ**, hoặc chạy `*skip-db*` (bước 7).

**`make` ở thư mục gốc báo `missing separator`**
- Do `configure-httpd` dùng space thay TAB (xem bước 6) — sửa bằng `sed`, hoặc tránh `make` ở root.

---

# Nguồn trên mạng cho project Andes

Chú thích: ✅ dùng được · ❌ chết/không truy cập · ⚠️ cảnh báo/không liên quan.
(Trạng thái kiểm tra ngày 2026-11-20.)

## 1. Mã nguồn chính thức
- ✅ https://github.com/bvds/andes — repo chính (thứ mình chạy). `default_branch = master`
  nhưng **có nhiều nhánh khác, gồm `stable`** (và `stable-with-logging`, `ubuntu-help-server`,
  `Andes2`...). Commit cuối 2018-05-30; license **LGPL-3.0** (kèm GPL-3.0 trong repo).
  Danh sách nhánh: https://api.github.com/repos/bvds/andes/branches ·
  `git clone -b stable https://github.com/bvds/andes.git`
- ✅ https://github.com/bvds/AndysComet — "Branch for Andes Physics Tutor"
- ✅ https://github.com/mnguyen4/AndysComet — fork sinh viên (whiteboard/chat, CometD)
- ✅ https://github.com/MattSmithASU/Andyscomet — bản AndysComet đầy đủ (Maven + CometD)

## 2. Trang chính thức
- ⚠️ http://www.andestutor.org/ — site chính; khi kiểm tra **không truy cập được**.
  Thử lưu trữ: https://web.archive.org/web/*/andestutor.org
- ❌ https://www.bvds.be/web-UI/ — server demo cũ; trả **503**
- ✅ Problem chooser (link trong `web-UI/login.html`): http://www.andestutor.org/sets/

## 3. Bộ đề (bản quyền — KHÔNG công khai)
- ❌ `problems/`, `solutions/` **không có** trên GitHub. Tìm `Andes-problems` chỉ ra
  các repo đại học không liên quan.
- ❌ Token `"Andes2Problem"` (đặc trưng của file `.prb`) **không được index công khai**.
- ✉️ Xin quyền: `help@andestutor.org` (truy cập SSH, theo `documentation/install.md`).
- Thay thế cục bộ: **583 file `.prb`** trong `references\problems\Andes1311\Problems\`.

## 4. Toolchain tải về
- ✅ SBCL — https://www.sbcl.org/ · bảng tải: https://www.sbcl.org/platform-table.html ·
  SourceForge: https://sourceforge.net/projects/sbcl/files/sbcl/ ·
  git: `git clone git://git.code.sf.net/p/sbcl/sbcl`
  - Windows x64: https://prdownloads.sourceforge.net/sbcl/sbcl-2.6.10-x86-64-windows-binary.msi
- ✅ Quicklisp — https://www.quicklisp.org/beta/ · file cài: https://beta.quicklisp.org/quicklisp.lisp
- ✅ Dojo 1.12 — https://download.dojotoolkit.org/release-1.12.2/dojo-release-1.12.2.zip ·
  git: https://github.com/dojo/dojo (tag `1.12`)
- ✅ Thư viện Lisp (Quicklisp tự tải): `hunchentoot`, `cl-json`, `usocket`, `bordeaux-threads`...
- ✅ MySQL/MariaDB, Apache, PHP (qua `apt`).

## 5. Tài liệu nghiên cứu
- ✅ VanLehn 2005 — *The Andes Physics Tutoring System: Five Years of Evaluations*
  (bản PDF cục bộ: `references\papers\VanLehn_2005_Andes_Five_Years.pdf`)
- ✅ DTIC ADA524093 — *An Assessment of the Andes Tutor* — https://archive.org/details/DTIC_ADA524093
- ✅ *Andes: A Coached Problem Solving Environment for Physics* —
  https://www.researchgate.net/publication/225129001_Andes_A_Coached_Problem_Solving_Environment_for_Physics
- ✅ *The Andes Physics Tutoring System: Lessons Learned* —
  https://www.researchgate.net/publication/220049813_The_Andes_Physics_Tutoring_System_Lessons_Learned
- ✅ Springer chapter — https://link.springer.com/chapter/10.1007/3-540-45108-0_17

## 6. ⚠️ CẢNH BÁO — nguồn KHÔNG liên quan (đừng nhầm)
- https://docs.andes.app/ và https://github.com/CURENT/andes — **ANDES là thư viện Python
  mô phỏng hệ thống điện**, KHÔNG phải gia sư Vật lý.
- https://andesapp.github.io/ — case study điện lực.

## 7. Đường dẫn nội bộ quan trọng (trong repo)
- Tài liệu: `documentation/install.md`, `documentation/server.md`,
  `documentation/develop.md`, `documentation/sgg.txt`, `documentation/data_structures.html`
- Lõi giải: `Knowledge/BubbleGraph.cl`, `KB/*.cl`, `Algebra/src/*.cpp`
- API web: `web-UI/andes/andes3.smd` (mô tả JSON-RPC, target `/andes-help`)
- Schema DB: `LogProcessing/database/*.sql`