"""Trang 1 - Dashboard: KPI + 6 biểu đồ Plotly của Nhi, có bộ lọc động ở thanh bên."""
import pandas as pd
import streamlit as st

from src import analytics
from src.common import lay_du_lieu_phan_tich

st.title("📊 Dashboard thị trường tuyển dụng")

du_lieu = lay_du_lieu_phan_tich()
if du_lieu.empty:
    st.info("Cơ sở dữ liệu đang trống. Hãy thêm tin ở trang **Quản lý việc làm** hoặc nạp dữ liệu trước.")
    st.stop()

# ---------------------------------------------------------------- Bộ lọc (thanh bên)
tat_ca_ky_nang = sorted({k for ds in du_lieu["ky_nang_it"] for k in ds})
tat_ca_dia_diem = sorted(du_lieu["dia_diem"].dropna().unique())
tat_ca_nguon = sorted(du_lieu["source"].dropna().unique())
tat_ca_nhom = sorted(du_lieu["category_group"].dropna().unique())
NGUONG_LUONG_BAT_THUONG = 500_000  # USD/năm
so_bat_thuong = 0

with st.sidebar:
    st.header("Bộ lọc")
    chi_it = st.toggle("Chỉ nhóm CNTT", value=False, help="Software & Engineering, Data & AI, DevOps & IT")
    nhom = st.multiselect("Nhóm vị trí", tat_ca_nhom, placeholder="Tất cả nhóm")
    ky_nang = st.multiselect(
        "Kỹ năng", tat_ca_ky_nang, placeholder="Tất cả kỹ năng",
        help="Giữ các tin có ít nhất một kỹ năng đã chọn.",
    )
    dia_diem = st.multiselect("Địa điểm", tat_ca_dia_diem, placeholder="Tất cả địa điểm")
    nguon = st.multiselect("Nguồn dữ liệu", tat_ca_nguon, placeholder="Tất cả nguồn")

    loai_ngoai_lai = st.checkbox(
        "Loại lương bất thường (> 500.000 USD/năm)", value=True,
        help="Các mức lương quá lớn thường do lỗi nhập liệu của nguồn (ví dụ khoảng 65.000–6.000.000 CAD). "
             "Tin vẫn được tính, chỉ bỏ mức lương đó khỏi KPI và biểu đồ lương.",
    )
    if loai_ngoai_lai:
        bat_thuong = du_lieu["luong_usd_nam"] > NGUONG_LUONG_BAT_THUONG
        so_bat_thuong = int(bat_thuong.sum())
        du_lieu = du_lieu.assign(luong_usd_nam=du_lieu["luong_usd_nam"].mask(bat_thuong))
    luong = du_lieu["luong_usd_nam"].dropna()
    if len(luong):
        lo, hi = int(luong.min() // 1000 * 1000), int(-(-luong.max() // 1000) * 1000)
        khoang_luong = st.slider("Khoảng lương (USD/năm)", lo, hi, (lo, hi), step=1000)
        gom_khong_luong = st.checkbox("Gồm cả tin không công bố lương", value=True)
    else:
        khoang_luong, gom_khong_luong = None, True
        st.caption("Chưa có tin nào có lương hợp lệ.")

    ngay = du_lieu["ngay"].dropna()
    khoang_ngay = None
    if ngay.nunique() > 1:
        d0, d1 = ngay.min().date(), ngay.max().date()
        khoang_ngay = st.date_input("Ngày đăng", (d0, d1), min_value=d0, max_value=d1)

# ---------------------------------------------------------------- Áp dụng lọc
loc = du_lieu
if chi_it:
    loc = loc[loc["category_group"].isin(analytics.NHOM_IT)]
if nhom:
    loc = loc[loc["category_group"].isin(nhom)]
if ky_nang:
    chon = set(ky_nang)
    loc = loc[loc["ky_nang_it"].map(lambda ds: bool(chon & set(ds)))]
if dia_diem:
    loc = loc[loc["dia_diem"].isin(dia_diem)]
if nguon:
    loc = loc[loc["source"].isin(nguon)]
if khoang_luong:
    trong_khoang = loc["luong_usd_nam"].between(*khoang_luong)
    loc = loc[trong_khoang | (loc["luong_usd_nam"].isna() & gom_khong_luong)]
if khoang_ngay and len(khoang_ngay) == 2:
    d0, d1 = (pd.Timestamp(d) for d in khoang_ngay)
    loc = loc[loc["ngay"].between(d0, d1) | loc["ngay"].isna()]

st.caption(f"Đang hiển thị **{len(loc)}** / {len(du_lieu)} tin sau khi lọc."
           + (f" Đã bỏ {so_bat_thuong} mức lương bất thường khỏi phần phân tích lương." if so_bat_thuong else ""))
if loc.empty:
    st.warning("Không có tin nào khớp bộ lọc. Hãy nới lỏng điều kiện ở thanh bên.")
    st.stop()

# ---------------------------------------------------------------- KPI
kpi = analytics.tinh_kpi(loc)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Tổng tin tuyển dụng", f"{kpi['tong_tin']:,}")
c2.metric(
    "Lương trung bình (USD/năm)",
    f"{kpi['luong_trung_binh_usd_nam']:,.0f}" if kpi["luong_trung_binh_usd_nam"] is not None else "—",
    help=f"Tính trên {kpi['so_tin_co_luong']} tin có lương quy đổi được.",
)
c3.metric(
    "Kỹ năng hot nhất",
    kpi["ky_nang_hot"] or "—",
    f"{kpi['so_tin_ky_nang_hot']} tin" if kpi["ky_nang_hot"] else None,
    delta_color="off", delta_arrow="off",
)
c4.metric(
    "Địa điểm tuyển nhiều nhất",
    kpi["dia_diem_top"] or "—",
    f"{kpi['so_tin_dia_diem_top']} tin" if kpi["dia_diem_top"] else None,
    delta_color="off", delta_arrow="off",
)
st.caption(
    "Thành phố: dữ liệu hiện chỉ ghi nhận quốc gia/khu vực nên KPI dùng *địa điểm* "
    "(không suy thành phố từ quốc gia). Cấp bậc suy từ tiêu đề tin."
)

# ---------------------------------------------------------------- Biểu đồ (6 figure của Nhi)
# Biểu đồ tròn: gộp địa điểm ngoài top 10 thành "Các địa điểm khác" để biểu đồ đọc được (KPI vẫn tính trên dữ liệu gốc).
top_dd = loc["dia_diem"].value_counts().head(10).index
loc_bieu_do = loc.assign(dia_diem=loc["dia_diem"].where(loc["dia_diem"].isin(top_dd), "Các địa điểm khác"))
hinh = analytics.tao_bieu_do(loc_bieu_do)  # [kỹ năng, lương theo nhóm, lương theo cấp bậc, lương từng tin, địa điểm, ngày đăng]
for chi_so_trai, chi_so_phai in [(0, 4), (1, 2), (3, 5)]:
    trai, phai = st.columns(2)
    trai.plotly_chart(hinh[chi_so_trai], width="stretch", key=f"bd_{chi_so_trai}")
    phai.plotly_chart(hinh[chi_so_phai], width="stretch", key=f"bd_{chi_so_phai}")

with st.expander("Xem bảng dữ liệu đã lọc"):
    cot = [c for c in ["id", "title", "company_name", "category_group", "dia_diem", "kinh_nghiem",
                       "luong_usd_nam", "publication_date", "url"] if c in loc.columns]
    bang = loc[cot].copy()
    st.dataframe(bang, hide_index=True, width="stretch")
    st.download_button("Tải CSV đã lọc", bang.to_csv(index=False).encode("utf-8-sig"),
                       "tin_tuyen_dung_da_loc.csv", "text/csv")
