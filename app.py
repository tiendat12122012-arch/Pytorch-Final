"""Điểm vào của ứng dụng Streamlit đa trang.

Chạy:  streamlit run app.py

Thêm trang mới (ví dụ Trang 3 - Cập nhật dữ liệu của Đạt): tạo file trong thư mục pages/
rồi thêm một dòng st.Page(...) vào danh sách TRANG bên dưới.
"""
import streamlit as st

st.set_page_config(page_title="Phân tích tuyển dụng IT", page_icon="📊", layout="wide")

TRANG = [
    st.Page("pages/1_Dashboard.py", title="Dashboard", icon="📊", default=True),
    st.Page("pages/2_Quan_ly_viec_lam.py", title="Quản lý việc làm", icon="🗂️"),
    st.Page("pages/3_Cap_Nhat_Du_Lieu.py", title="Cập nhật dữ liệu", icon="🔄"), 
]

st.navigation(TRANG).run()
