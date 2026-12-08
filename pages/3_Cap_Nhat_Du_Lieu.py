from src.common import xoa_cache_du_lieu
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

st.title("🔄 Cập nhật dữ liệu")

# --- 1. TRẠNG THÁI DB HIỆN TẠI ---
db = QuanLyCSDLTuyenDung()
try:
    tong_truoc = db.dem_so_tin()
    tin_moi_nhat = db.xem_danh_sach(limit=1)
    so_nguon = db.conn.execute("SELECT COUNT(DISTINCT source) FROM jobs").fetchone()[0]
finally:
    db.dong_ket_noi()

ngay_moi_nhat = (tin_moi_nhat[0].get("publication_date") or "")[:10] if tin_moi_nhat else "—"

col1, col2, col3 = st.columns(3)
col1.metric("Tổng số tin", f"{tong_truoc:,}")
col2.metric("Nguồn hiện có", f"{so_nguon} nguồn")
col3.metric("Tin mới nhất", ngay_moi_nhat or "—")

st.divider()

# --- 2. THU THẬP DỮ LIỆU MỚI ---
st.subheader("Thu thập dữ liệu mới")

NGUON_MAP = {
    "Tất cả nguồn (7 nguồn)": None,
    "Remotive": lay_remotive,
    "Remote OK": lay_remoteok,
    "Working Nomads": lay_workingnomads,
    "Jobicy": lay_jobicy,
    "Himalayas": lay_himalayas,
    "Arbeitnow": lay_arbeitnow,
    "We Work Remotely": lay_weworkremotely,
}

chon_nguon = st.selectbox("Chọn nguồn dữ liệu", list(NGUON_MAP.keys()))

if st.button("Cập nhật ngay", type="primary"):
    bat_dau = time.time()

    with st.status("Đang cập nhật dữ liệu...", expanded=True) as status:
        try:
            st.write("Đang tải dữ liệu từ nguồn...")
            ham_cao = NGUON_MAP[chon_nguon]
            if ham_cao is None:
                du_lieu_tho, thong_ke_nguon = thu_thap_tat_ca_nguon()
            else:
                du_lieu_tho = ham_cao()
                thong_ke_nguon = {chon_nguon: len(du_lieu_tho)}

            if not du_lieu_tho:
                status.update(label="Không có dữ liệu trả về từ nguồn.", state="error")
                st.stop()

            st.write(f"Đã tải {len(du_lieu_tho):,} bản ghi.")

            st.write("Đang làm sạch và chuẩn hóa dữ liệu...")
            du_lieu_sach = clean_all_jobs(du_lieu_tho)
            st.write(f"Còn {len(du_lieu_sach):,} bản ghi hợp lệ sau khi lọc trùng.")

            st.write("Đang lưu vào cơ sở dữ liệu...")
            db_sync = QuanLyCSDLTuyenDung()
            try:
                so_xu_ly = db_sync.them_nhieu_tin(du_lieu_sach, ghi_de_neu_trung=True)
                tong_sau = db_sync.dem_so_tin()
                xoa_cache_du_lieu()
            finally:
                db_sync.dong_ket_noi()

            so_them_moi = max(0, tong_sau - tong_truoc)
            so_cap_nhat = max(0, so_xu_ly - so_them_moi)
            thoi_gian = round(time.time() - bat_dau, 2)

            status.update(label=f"Hoàn tất sau {thoi_gian} giây", state="complete", expanded=False)

            st.success(
                f"Đã cập nhật xong: tổng {tong_sau:,} tin "
                f"(thêm mới {so_them_moi:,}, cập nhật {so_cap_nhat:,})."
            )

            if len(thong_ke_nguon) > 1:
                st.write("**Số lượng theo từng nguồn**")
                df_tk = pd.DataFrame(
                    [{"Nguồn": k, "Số tin": v} for k, v in thong_ke_nguon.items()]
                )
                st.dataframe(df_tk, use_container_width=True, hide_index=True)

            st.write("**Một số tin vừa cập nhật**")
            df_preview = pd.DataFrame(du_lieu_sach[:10])
            cot_hien_thi = {
                "source": "Nguồn",
                "title": "Tiêu đề",
                "company_name": "Công ty",
                "location": "Địa điểm",
                "salary_raw": "Lương",
                "skills": "Kỹ năng",
            }
            cot_co = [c for c in cot_hien_thi if c in df_preview.columns]
            st.dataframe(
                df_preview[cot_co].rename(columns=cot_hien_thi),
                use_container_width=True,
                hide_index=True,
            )

        except Exception as e:
            status.update(label="Cập nhật thất bại", state="error")
            st.error(f"Chi tiết lỗi: {e}")