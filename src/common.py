"""Hàm dùng chung cho các trang Streamlit (phần giao diện - TV4 Ngọc).

Không sửa database.py (Xuân) và analytics.py (Nhi); chỉ gọi lại các hàm của hai module đó.
"""
import os
from contextlib import contextmanager
from pathlib import Path

import streamlit as st

from src import analytics
from src.database import QuanLyCSDLTuyenDung

THU_MUC = Path(__file__).resolve().parent


def duong_dan_db() -> Path:
    """Đường dẫn CSDL. Có thể đổi bằng biến môi trường TUYEN_DUNG_DB (dùng khi kiểm thử)."""
    return Path(os.environ.get("TUYEN_DUNG_DB", THU_MUC.parent / "data" / "tuyen_dung.db"))


@contextmanager
def mo_csdl():
    """Mở kết nối mới cho mỗi lần chạy trang (SQLite không dùng chung kết nối giữa các luồng)."""
    db = QuanLyCSDLTuyenDung(duong_dan_db())
    try:
        yield db
    finally:
        db.dong_ket_noi()


@st.cache_data(show_spinner=False)
def _tai_du_lieu(duong_dan: str, dau_thoi_gian: int):
    return analytics.doc_du_lieu(duong_dan)


def lay_du_lieu_phan_tich():
    """DataFrame đã chuẩn hóa của Nhi; tự đọc lại khi file DB thay đổi."""
    p = duong_dan_db()
    if not p.is_file():
        with mo_csdl():  # tạo CSDL rỗng nếu chưa có
            pass
    return _tai_du_lieu(str(p), p.stat().st_mtime_ns)


def xoa_cache_du_lieu():
    _tai_du_lieu.clear()


def hien_thong_bao_cho():
    """Hiện thông báo lưu trong session_state sau khi trang chạy lại (Thêm/Sửa/Xóa xong)."""
    tb = st.session_state.pop("thong_bao", None)
    if tb:
        loai, noi_dung = tb
        getattr(st, loai)(noi_dung)
