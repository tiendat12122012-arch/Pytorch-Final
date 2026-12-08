# Hệ thống Thu thập, Quản lý và Phân tích Thị trường Tuyển dụng CNTT

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://pytorch-final-4ycooqrwskdyrjbe9okvbh.streamlit.app)

Đồ án cuối kỳ học phần **Lập trình Python (COMP1804)** — Trường Đại học Sư phạm TP.HCM (HCMUE).  
Ứng dụng giải quyết bài toán tự động hóa thu thập dữ liệu việc làm CNTT từ nhiều nguồn API/RSS quốc tế, làm sạch và chuẩn hóa kỹ năng/mức lương, lưu trữ vào cơ sở dữ liệu SQLite và trực quan hóa xu hướng tuyển dụng trên giao diện web tương tác Streamlit.

---

## 1. Đường dẫn triển khai trực tuyến (Live Demo)

- **Ứng dụng Web (Streamlit Community Cloud):** [https://pytorch-final-4ycooqrwskdyrjbe9okvbh.streamlit.app](https://pytorch-final-4ycooqrwskdyrjbe9okvbh.streamlit.app)
- **Mã nguồn (GitHub Repository):** [https://github.com/tiendat12122012-arch/Pytorch-Final](https://github.com/tiendat12122012-arch/Pytorch-Final)

---

## 2. Chức năng chính của hệ thống

Hệ thống được tổ chức theo luồng xử lý dữ liệu khép kín:  
`Nguồn dữ liệu (API/RSS)` ➔ `Thu thập (scraper.py)` ➔ `Làm sạch & Chuẩn hóa (cleaner.py)` ➔ `Lưu trữ SQLite (database.py)` ➔ `Phân tích (analytics.py)` ➔ `Ứng dụng Web (Streamlit)`

### a. 📊 Dashboard Phân tích Thị trường (`pages/1_Dashboard.py`)
- Hiển thị các chỉ số tổng quan (KPI Cards): tổng số tin tuyển dụng (**4.136+ tin**), mức lương trung bình (USD/năm), kỹ năng có nhu cầu cao nhất và thị trường tuyển dụng sôi động nhất.
- Bộ lọc tương tác đa chiều theo nhóm vị trí CNTT, kỹ năng chuyên môn, địa điểm và nguồn dữ liệu.
- Hệ thống biểu đồ tương tác **Plotly**: Top kỹ năng phổ biến, phân bố mức lương theo cấp bậc/vị trí, cơ cấu địa điểm tuyển dụng và so sánh nguồn tin.

### b. 🗂️ Quản lý Việc làm CRUD (`pages/2_Quan_ly_viec_lam.py`)
- Tra cứu, tìm kiếm theo từ khóa (tiêu đề, công ty, kỹ năng) và phân trang danh sách tin tuyển dụng từ SQLite.
- Hỗ trợ đầy đủ các thao tác cơ sở dữ liệu: **Thêm mới tin tuyển dụng**, **Xem chi tiết**, **Cập nhật/Chỉnh sửa thông tin** và **Xóa bản ghi**.

### c. 🔄 Cập nhật Dữ liệu Trực tiếp — Live Pipeline (`pages/3_Cap_Nhat_Du_Lieu.py`)
- Cho phép kích hoạt thu thập dữ liệu thời gian thực từ **7 nguồn tuyển dụng công khai** (chọn từng nguồn đơn lẻ hoặc chạy đa luồng tất cả 7 nguồn):
  - **6 JSON REST API:** Remotive, Remote OK, Working Nomads, Jobicy, Himalayas, Arbeitnow.
  - **1 XML / RSS Feed:** We Work Remotely.
- Tự động loại bỏ thẻ HTML, tách từ khóa kỹ năng CNTT, quy đổi mức lương về USD/năm và nạp chống trùng lặp vào SQLite (`ON CONFLICT(id) DO UPDATE`), đồng thời làm mới bộ nhớ đệm (`@st.cache_data`) của toàn bộ ứng dụng.

---

## 3. Cấu trúc thư mục dự án

```text
Pytorch-Final/
├── app.py                      # Điểm vào chính & điều hướng đa trang (st.navigation)
├── chay_app.bat                # Script khởi chạy nhanh ứng dụng trên Windows
├── requirements.txt            # Danh sách thư viện Python phụ thuộc
├── README.md                   # Tài liệu hướng dẫn dự án
├── .gitignore                  # Cấu hình bỏ qua file tạm (.venv, __pycache__) khi push Git
├── .devcontainer/              # Cấu hình môi trường container phát triển
├── .streamlit/
│   └── config.toml             # Cấu hình giao diện và bảng màu Streamlit
├── data/
│   ├── tuyen_dung.db           # Cơ sở dữ liệu SQLite chính của ứng dụng
│   ├── dataset_mau.json        # Bộ dữ liệu mẫu (100 bản ghi) định dạng JSON
│   └── dataset_mau.csv         # Bộ dữ liệu mẫu (100 bản ghi) định dạng CSV
├── pages/
│   ├── 1_Dashboard.py          # Trang 1: Dashboard thống kê & biểu đồ Plotly
│   ├── 2_Quan_ly_viec_lam.py   # Trang 2: Tìm kiếm & CRUD cơ sở dữ liệu
│   └── 3_Cap_Nhat_Du_Lieu.py   # Trang 3: Kích hoạt cào dữ liệu Live Pipeline
├── scripts/
│   ├── table.sql               # Lược đồ tạo bảng và chỉ mục SQLite
│   ├── nap_du_lieu.py          # Script nạp dữ liệu hàng loạt từ file JSON/CSV vào CSDL
│   ├── nap_du_lieu_mau.py      # Script làm sạch và nạp dữ liệu mẫu từ dataset_mau.json
│   ├── test_crud.py            # Kiểm thử các thao tác CRUD
│   ├── test_analytics.py       # Kiểm thử hàm phân tích dữ liệu
│   └── test_giao_dien.py       # Kiểm thử dữ liệu hiển thị giao diện
└── src/
    ├── __init__.py             # Khai báo package Python
    ├── common.py               # Kết nối CSDL dùng chung & quản lý cache
    ├── scraper.py              # Module thu thập dữ liệu đa luồng từ 7 nguồn API/RSS
    ├── cleaner.py              # Module làm sạch HTML, tách kỹ năng & chuẩn hóa lương
    ├── database.py             # Module quản lý SQLite (CRUD & Upsert)
    └── analytics.py            # Module tính toán thống kê & dựng biểu đồ Plotly
```

---

## 4. Hướng dẫn cài đặt và chạy trên máy cục bộ (Local)

### a. Yêu cầu môi trường
- Python **3.10** trở lên (khuyến nghị Python **3.11**).

### b. Các bước thực hiện

**Bước 1. Clone repository về máy:**
```bash
git clone [https://github.com/tiendat12122012-arch/Pytorch-Final.git](https://github.com/tiendat12122012-arch/Pytorch-Final.git)
cd Pytorch-Final
```

**Bước 2. Tạo và kích hoạt môi trường ảo (khuyến nghị):**
```bash
python -m venv .venv
# Trên Windows (PowerShell / CMD):
.venv\Scripts\activate
# Trên macOS / Linux:
source .venv/bin/activate
```

**Bước 3. Cài đặt các thư viện cần thiết:**
```bash
pip install -r requirements.txt
```

**Bước 4. Khởi chạy ứng dụng Streamlit:**
```bash
streamlit run app.py
```
> **Mẹo trên Windows:** Có thể chạy trực tiếp file `chay_app.bat` để tự động kích hoạt môi trường và mở ứng dụng.  
> Sau khi khởi chạy, truy cập ứng dụng tại địa chỉ `http://localhost:8501`.

---

## 5. Nạp dữ liệu & Kiểm thử hệ thống

Cơ sở dữ liệu `data/tuyen_dung.db` đã được đóng gói sẵn dữ liệu chuẩn hóa. Nếu cần nạp thêm từ bộ dữ liệu mẫu hoặc chạy kiểm thử các module, thực hiện các lệnh sau tại thư mục gốc dự án:

```bash
# Làm sạch và nạp dữ liệu mẫu (data/dataset_mau.json) vào SQLite:
python scripts/nap_du_lieu_mau.py

# Chạy kiểm thử CRUD, thống kê và dữ liệu giao diện:
python scripts/test_crud.py
python scripts/test_analytics.py
python scripts/test_giao_dien.py
```

---

## 6. Phân công nhiệm vụ nhóm

| STT | Thành viên | Vai trò & Nhiệm vụ chính | Module phụ trách | Đóng góp |
| :-: | :--- | :--- | :--- | :-: |
| 1 | **Nguyễn Tiến Đạt** | Trưởng nhóm; tích hợp toàn bộ hệ thống, xây dựng trang Cập nhật dữ liệu Live Pipeline, quản lý GitHub, triển khai Streamlit Cloud, tổng hợp báo cáo & slide. | `app.py`, `pages/3_Cap_Nhat_Du_Lieu.py`, Deploy & Docs | 20% |
| 2 | **Lý Ngọc My** | Thiết kế và lập trình module thu thập dữ liệu đa luồng từ 7 nguồn API/RSS; xử lý làm sạch HTML, tách kỹ năng CNTT và chuẩn hóa lương. | `src/scraper.py`, `src/cleaner.py` | 20% |
| 3 | **Nguyễn Thị Thanh Xuân** | Thiết kế lược đồ cơ sở dữ liệu SQLite, xây dựng lớp quản lý kết nối, nạp chống trùng lặp (Upsert) và các thao tác CRUD. | `src/database.py`, `scripts/table.sql`, `scripts/nap_du_lieu.py` | 20% |
| 4 | **Phạm Yến Nhi** | Xây dựng các hàm thống kê chỉ số thị trường, phân tích kỹ năng/lương/địa điểm và thiết kế hệ thống biểu đồ tương tác Plotly. | `src/analytics.py`, `scripts/test_analytics.py` | 20% |
| 5 | **Nguyễn Hoàng Hồng Ngọc** | Thiết kế giao diện người dùng Streamlit, xây dựng trang Dashboard phân tích, trang Quản lý việc làm CRUD và bộ lọc dữ liệu. | `pages/1_Dashboard.py`, `pages/2_Quan_ly_viec_lam.py`, `src/common.py` | 20% |
| | **Tổng cộng** | **Hoàn thiện trọn vẹn 5 giai đoạn từ Thu thập, Làm sạch, Lưu trữ SQLite, Phân tích đến Giao diện Streamlit & Triển khai Cloud** | **Toàn bộ hệ thống (`Pytorch-Final`)** | **100%** |

---

## 7. Công nghệ sử dụng

- **Ngôn ngữ:** Python 3.11
- **Giao diện Web & Triển khai:** Streamlit, Streamlit Community Cloud
- **Thu thập & Xử lý dữ liệu:** `requests`, `beautifulsoup4`, `pandas`, `re`, `xml.etree.ElementTree`, `concurrent.futures`
- **Cơ sở dữ liệu:** SQLite (`sqlite3`)
- **Trực quan hóa dữ liệu:** Plotly (`plotly.express`, `plotly.graph_objects`)
