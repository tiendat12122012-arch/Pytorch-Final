import time
import pandas as pd
import streamlit as st

from src.scraper import (
    thu_thap_tat_ca_nguon,
    lay_remotive,
    lay_jobicy,
    lay_remoteok,
    lay_workingnomads,
    lay_arbeitnow,
    lay_himalayas,
    lay_weworkremotely,
)
from src.cleaner import clean_all_jobs
from src.database import QuanLyCSDLTuyenDung

st.set_page_config(page_title="Cập nhật dữ liệu Live", page_icon="🔄", layout="wide")

st.title("🔄 Cập nhật dữ liệu tuyển dụng trực tiếp (Live Pipeline)")
st.caption("Luồng xử lý: Thu thập từ API/RSS (scraper.py) ➔ Làm sạch, tách kỹ năng & quy đổi lương (cleaner.py) ➔ Nạp chống trùng lặp (database.py).")

# --- 1. TRẠNG THÁI DB HIỆN TẠI ---
db = QuanLyCSDLTuyenDung()
try:
    tong_truoc = db.dem_so_tin()
    tin_moi_nhat = db.xem_danh_sach(limit=5)
finally:
    db.dong_ket_noi()

col1, col2, col3 = st.columns(3)
col1.metric("Tổng số tin trong CSDL", f"{tong_truoc:,} tin")
col2.metric("Số nguồn tích hợp", "7 nguồn (6 API + 1 RSS)")
col3.metric("Cơ chế lưu trữ", "SQLite (Upsert theo ID)")

st.divider()

# --- 2. ĐIỀU KHIỂN KÍCH HOẠT PIPELINE ---
st.subheader("Kích hoạt thu thập dữ liệu mới")

NGUON_MAP = {
    "Tất cả 7 nguồn (Chạy đa luồng song song)": None,
    "Remotive (JSON API - Nhanh)": lay_remotive,
    "Remote OK (JSON API - Giàu tags kỹ năng)": lay_remoteok,
    "Working Nomads (JSON API)": lay_workingnomads,
    "Jobicy (JSON API - Có thông tin lương)": lay_jobicy,
    "Himalayas (JSON API - Có min/max salary)": lay_himalayas,
    "Arbeitnow (JSON API - Thị trường châu Âu)": lay_arbeitnow,
    "We Work Remotely (XML / RSS Feed)": lay_weworkremotely,
}

chon_nguon = st.selectbox(
    "Chọn nguồn thu thập:",
    list(NGUON_MAP.keys()),
    help="Khi thuyết trình Demo trực tiếp, nên chọn 1 nguồn đơn lẻ để hoàn tất trong 2–4 giây."
)

if st.button("🚀 Bắt đầu cào & Đồng bộ vào CSDL", type="primary", use_container_width=True):
    bat_dau = time.time()

    with st.status("Đang thực thi Data Pipeline...", expanded=True) as status:
        try:
            # BƯỚC 1: CÀO DỮ LIỆU THÔ (scraper.py - My)
            st.write("⏳ **Bước 1/3:** Đang kết nối và thu thập dữ liệu từ nguồn...")
            ham_cao = NGUON_MAP[chon_nguon]
            if ham_cao is None:
                du_lieu_tho, thong_ke_nguon = thu_thap_tat_ca_nguon()
            else:
                du_lieu_tho = ham_cao()
                thong_ke_nguon = {chon_nguon.split(" (")[0]: len(du_lieu_tho)}

            if not du_lieu_tho:
                status.update(label="Không thu thập được bản ghi nào từ nguồn.", state="error")
                st.stop()

            st.write(f"✅ Thu thập thành công **{len(du_lieu_tho):,}** bản ghi thô.")

            # BƯỚC 2: LÀM SẠCH, TÁCH SKILL & CHUẨN HÓA LƯƠNG (cleaner.py - My)
            st.write("⏳ **Bước 2/3:** Đang loại bỏ HTML, tách kỹ năng CNTT và quy đổi lương USD/VNĐ...")
            du_lieu_sach = clean_all_jobs(du_lieu_tho)
            st.write(f"✅ Chuẩn hóa hoàn tất: **{len(du_lieu_sach):,}** bản ghi hợp lệ (đã lọc trùng trong lô).")

            # BƯỚC 3: NẠP CHỐNG TRÙNG LẶP VÀO SQLITE (database.py - Xuân)
            st.write("⏳ **Bước 3/3:** Đang ghi vào cơ sở dữ liệu SQLite (`ON CONFLICT(id) DO UPDATE`)...")
            db_sync = QuanLyCSDLTuyenDung()
            try:
                so_xu_ly = db_sync.them_nhieu_tin(du_lieu_sach, ghi_de_neu_trung=True)
                tong_sau = db_sync.dem_so_tin()
            finally:
                db_sync.dong_ket_noi()

            so_them_moi = max(0, tong_sau - tong_truoc)
            so_cap_nhat = max(0, so_xu_ly - so_them_moi)
            thoi_gian = round(time.time() - bat_dau, 2)

            status.update(label=f"Hoàn tất cập nhật sau {thoi_gian} giây!", state="complete", expanded=False)

            # HIỂN THỊ KẾT QUẢ CHI TIẾT
            st.success(
                f"🎉 Đồng bộ thành công! Tổng CSDL tăng từ **{tong_truoc:,}** lên **{tong_sau:,}** tin "
                f"(Thêm mới: **{so_them_moi:,}** | Cập nhật tin cũ: **{so_cap_nhat:,}**)."
            )

            # Hiển thị thống kê theo từng nguồn nếu chạy tất cả
            if len(thong_ke_nguon) > 1:
                st.write("**Thống kê số lượng thu thập theo từng nguồn:**")
                df_tk = pd.DataFrame(
                    [{"Nguồn dữ liệu": k, "Số tin thu thập": v} for k, v in thong_ke_nguon.items()]
                )
                st.dataframe(df_tk, use_container_width=True, hide_index=True)

            # Xem trước 10 bản ghi vừa chuẩn hóa
            st.write("**Xem trước 10 bản ghi sau khi qua `cleaner.py`:**")
            df_preview = pd.DataFrame(du_lieu_sach[:10])
            cot_hien_thi = [
                c for c in ["source", "title", "company_name", "location", "salary_raw", "min_salary_usd", "max_salary_usd", "skills"]
                if c in df_preview.columns
            ]
            st.dataframe(df_preview[cot_hien_thi], use_container_width=True, hide_index=True)

        except Exception as e:
            status.update(label="Pipeline gặp lỗi khi thực thi!", state="error")
            st.error(f"Chi tiết lỗi: {e}")