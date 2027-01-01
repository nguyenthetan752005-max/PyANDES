# PyANDES Repository

Repository nay chua ma nguon chinh cua **PyANDES** (he gia su thong minh da mon hoc theo mo hinh Andes Physics Tutor) va ma nguon tham chieu **Andes goc**.

## Cau truc thu muc

| Thu muc | Vai tro | Quyen sua |
|---|---|---|
| `PyANDES/` | Ma nguon chinh (Python 3.12, PyQt6, CLIPSpy, SymPy, SQLite), test va tai lieu | Co |
| `ANDES_Origin/` | Ma nguon va tai lieu tham chieu Andes goc (chi doc) | Khong |

Chi tiet tinh nang, cach cai dat va su dung xem tai `PyANDES/README.md`.

---

## Chuan thiet ke & quy dinh ky thuat

Moi thanh vien va cong cu ho tro lap trinh khi chinh sua `PyANDES/` can tuan thu 6 nhom chuan sau:

| # | Nhom | Chuan ap dung | Cach kiem chung |
|---|---|---|---|
| 1 | **Architecture** | Modular Monolith + Layered Architecture (`ui/` -> `application/` -> `tutor/` -> `domain`/`engine/` -> `storage/`) | `Import Linter`, `tests/test_architecture.py` |
| 2 | **Object-Oriented Design** | SOLID (SRP, OCP, LSP, ISP, DIP) | Review thiet ke, `tests/test_architecture.py` |
| 3 | **Separation of Responsibilities** | Separation of Concerns (khong dat logic nghiep vu, SQLite, hoac LLM truc tiep trong widget; khong dat van ban hien thi trong file `.clp`) | `Import Linter`, kiem tra AST tinh |
| 4 | **Code Quality** | DRY, KISS, YAGNI (khong tao abstraction/interface rong khi chua co use case thuc te) | `Ruff`, code review |
| 5 | **Dependency Management** | Dependency Injection (tiem `repo`, `engine`, `advisor`, `provider` qua constructor; han che global state) | Review, unit test voi fake/mock |
| 6 | **Module Communication** | Interface Contracts (`typing.Protocol` trong `pyandes/core/protocol.py`) + Type Hinting day du tren API cong khai | `mypy` / `pyright` |

### 5 bat bien kien truc khong duoc pha

1. `pyandes/ui/**` **khong** import `pyandes.engine` truc tiep (chi giao tiep qua protocol trong `core/protocol.py`).
2. Tep `.clp` chi chua ky hieu tieng Anh va khoa i18n, **khong** chua van ban hien thi.
3. Moi luat CLIPS sinh ket luan phai co anti-loop guard `(not (equation-derived (id "...")))`.
4. Them chuyen de KB moi = chi them file `.clp` duoi `pyandes/kb/<subject>/`, khong sua engine (OCP).
5. Moi khoa `kb.*` va `tr("...")` phai ton tai dong thoi trong ca `vi.json` va `en.json`.

### Quy trinh truoc khi sua code

1. Doc module, protocol, repository va test lien quan.
2. Chay baseline test va ghi nhan ket qua truoc khi sua; khong sua test chi de ep pass.
3. Lap bang anh xa `yeu cau -> module hien tai -> thay doi can thiet -> test`.
4. Trien khai theo tung vertical slice (UI -> service -> persistence -> test -> docs).
5. Thay doi lon ve schema hoac du lieu cu can co `schema_version`, migration va xac nhan cua nhom.

---

## Cong cu kiem tra tu dong (Quality Gates)

| Cong cu | Muc dich | Lenh chay (trong `PyANDES/`) |
|---|---|---|
| **Ruff** | Coding style, sap xep imports, loi tinh thuong gap | `python -m ruff check pyandes` |
| **Pyright / mypy** | Kiem tra Type Hinting va Interface Contracts | `mypy pyandes` hoac `pyright pyandes` |
| **pytest** | Unit test va Integration test | `python -m pytest pyandes/tests -q` |
| **pytest-qt** | Kiem thu giao dien PyQt6 tu dong | Chay cung `pytest` (headless) |
| **Import Linter** | Kiem soat dependency giua cac package/layer | `lint-imports` |
| **pre-commit** | Tu dong chay kiem tra truoc moi commit | `pre-commit run --all-files` |

### Cai dat moi truong phat trien

```powershell
cd PyANDES
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pre-commit install
```

### Lenh kiem tra nhanh

```powershell
cd PyANDES
python -m ruff check pyandes
python -m pytest pyandes/tests -q
python -m pyandes.evaluate
python -m pyandes.evaluate --held-out
python -m pyandes.evaluate_steps
```

## Quy tac chung khi dong gop

- Khong chinh sua `ANDES_Origin/` (chi dung tham khao).
- Khong commit du lieu runtime (`settings.json`, `history.db`, `workspaces/`, `*.log`, `__pycache__/`, `.pytest_cache/`).
- Khong dung emoji trong ma nguon, comment, log, nhan UI hoac tai lieu ky thuat.
- Khi tich hop LLM: LLM la thanh phan tuy chon co fallback offline; khong tin truong tu khai bao tu LLM (`is_correct`, `contains_final_answer`); khong goi API that trong unit test.
- Khong nham lan `ANDES` (Andes Physics Tutor) voi thu vien mo phong he thong dien `CURENT/andes`.

## Tai lieu ky thuat chinh

- `PyANDES/README.md` — Tong quan san pham va huong dan cai dat.
- `PyANDES/docs/PHASE0_AUDIT.md` — Bao cao audit hien trang va lo trinh tai thiet ke.
- `PyANDES/docs/KNOWLEDGE_BASE_SPEC.md` — Dac ta Co so Tri thuc & kien truc Neuro-Symbolic.
- `PyANDES/docs/KB_PARITY_PLAN.md` — Ke hoach mo rong KB theo tung lat cat.
- `PyANDES/docs/ERROR_LOG.md` — Nhat ky ra soat va sua loi.
