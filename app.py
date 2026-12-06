import streamlit as st
from src.database import QuanLyCSDLTuyenDung

st.set_page_config(
    page_title="Phân tích Thị trường Tuyển dụng IT",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Hệ thống Thu thập & Phân tích Thị trường Tuyển dụng CNTT")
st.markdown("Đồ án môn **Lập trình Python (COMP1804)** — Nhóm thực hiện: **Đạt, My, Xuân, Nhi, Ngọc**.")

db = QuanLyCSDLTuyenDung()
try:
    tong_tin = db.dem_so_tin()
finally:
    db.dong_ket_noi()

st.info(f"💾 Cơ sở dữ liệu hiện đang lưu trữ **{tong_tin:,}** tin tuyển dụng đã qua làm sạch và chuẩn hóa.")

st.markdown("""
### Chức năng chính của hệ thống
Chọn trang ở thanh điều hướng bên trái:
- **1. Dashboard:** Thống kê chỉ số KPI và các biểu đồ tương tác về kỹ năng CNTT, mức lương theo vị trí/cấp bậc và khu vực tuyển dụng.
- **2. Quản lý việc làm:** Tra cứu, lọc đa điều kiện và thực hiện nghiệp vụ Thêm / Sửa / Xóa tin tuyển dụng.
- **3. Cập nhật dữ liệu:** Kích hoạt trực tiếp luồng thu thập dữ liệu (Live Pipeline) từ 7 nguồn API/RSS và đồng bộ chống trùng lặp vào cơ sở dữ liệu.
""")