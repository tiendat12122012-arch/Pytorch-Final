"""Trang 2 - Quản lý việc làm: bảng dữ liệu + form Thêm / Sửa / Xóa, gọi trực tiếp hàm CRUD của Xuân."""
import sqlite3
import uuid
from datetime import date, datetime

import streamlit as st

from src.cleaner import TY_GIA_VE_USD
from src.common import hien_thong_bao_cho, mo_csdl, xoa_cache_du_lieu

NHOM_MAC_DINH = ["Software & Engineering", "Data & AI", "DevOps & IT", "Product & Management", "Design",
                 "Sales & Marketing", "Customer Support", "Admin & Operations", "Finance & Legal",
                 "HR & Recruiting", "Healthcare & Education", "Other"]
LOAI_MAC_DINH = ["Full-time", "Part-time", "Contract", "Internship", "Temporary", "Unknown"]
CHU_KY = ["year", "month", "hour"]
CHU_KY_HIEN = {"year": "năm", "month": "tháng", "hour": "giờ"}
SAP_XEP = {"Ngày đăng": "publication_date", "Lương tối đa": "salary_max", "Lương tối thiểu": "salary_min",
           "Số tag": "so_tag", "Tiêu đề": "title", "Công ty": "company_name"}
KHONG_CHON = "— chưa chọn —"

st.title("🗂️ Quản lý tin tuyển dụng")
hien_thong_bao_cho()
st.session_state.setdefault("phien_bang", 0)
st.session_state.setdefault("phien_them", 0)


# ------------------------------------------------------------------ tiện ích
def gia_tri_khac_nhau(db, cot):
    return [r[0] for r in db.conn.execute(
        f"SELECT DISTINCT {cot} FROM v_jobs_full WHERE {cot} IS NOT NULL AND {cot} != '' ORDER BY 1")]


def hop_nhat(co_san, mac_dinh):
    return list(dict.fromkeys([*co_san, *mac_dinh]))


def tach_phay(chuoi):
    return [x.strip() for x in (chuoi or "").replace("|", ",").split(",") if x.strip()]


def doc_ngay(chuoi):
    try:
        return datetime.strptime(str(chuoi)[:10], "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def hien_luong(t):
    if not t.get("salary_min") and not t.get("salary_max"):
        return "Không công bố"
    lo, hi = t.get("salary_min"), t.get("salary_max")
    khoang = f"{lo:,.0f}" if lo == hi else f"{lo or 0:,.0f}–{hi or 0:,.0f}"
    return f"{khoang} {t.get('salary_currency') or ''}/{CHU_KY_HIEN.get(t.get('salary_period'), t.get('salary_period') or '')}".strip()


def ve_form(tien_to, md, nhom_opts, loai_opts, tien_te_opts):
    """Vẽ các ô nhập (dùng chung cho Thêm và Sửa). Trả về dict giá trị thô."""
    k = lambda ten: f"{tien_to}_{ten}"  # noqa: E731
    f = {}
    c1, c2 = st.columns(2)
    f["title"] = c1.text_input("Tiêu đề vị trí *", md.get("title", ""), key=k("title"))
    f["company_name"] = c2.text_input("Công ty *", md.get("company_name", ""), key=k("company"))

    c1, c2, c3 = st.columns(3)
    nhom_hien_tai = md.get("category_group") or "Other"
    f["category_group"] = c1.selectbox("Nhóm vị trí", hop_nhat([nhom_hien_tai], nhom_opts), key=k("nhom"))
    f["category"] = c2.text_input("Chuyên môn (category)", md.get("category", "") if md.get("category") != "Unknown" else "", key=k("cat"))
    loai_hien_tai = md.get("job_type") or "Full-time"
    f["job_type"] = c3.selectbox("Hình thức", hop_nhat([loai_hien_tai], loai_opts), key=k("loai"))

    c1, c2, c3 = st.columns(3)
    f["publication_date"] = c1.date_input("Ngày đăng", doc_ngay(md.get("publication_date")) or date.today(), key=k("ngay"))
    f["locations"] = c2.text_input("Địa điểm (cách nhau bằng dấu phẩy)", ", ".join(md.get("locations_list", [])) if md.get("locations") != "Unknown" else "", key=k("dd"))
    f["source"] = c3.text_input("Nguồn", md.get("source") or "Manual", key=k("nguon"))

    c1, c2 = st.columns(2)
    f["is_remote"] = c1.checkbox("Làm việc từ xa (remote)", bool(md.get("is_remote")), key=k("remote"))
    f["is_worldwide"] = c2.checkbox("Tuyển toàn cầu (worldwide)", bool(md.get("is_worldwide")), key=k("ww"))

    st.markdown("**Mức lương** (để 0 nếu không công bố)")
    c1, c2, c3, c4 = st.columns(4)
    f["salary_min"] = c1.number_input("Tối thiểu", 0.0, value=float(md.get("salary_min") or 0.0), step=500.0, format="%.0f", key=k("smin"))
    f["salary_max"] = c2.number_input("Tối đa", 0.0, value=float(md.get("salary_max") or 0.0), step=500.0, format="%.0f", key=k("smax"))
    tt = md.get("salary_currency") or "USD"
    f["salary_currency"] = c3.selectbox("Tiền tệ", hop_nhat([tt], tien_te_opts), key=k("tt"))
    ck = md.get("salary_period") or "year"
    f["salary_period"] = c4.selectbox("Chu kỳ", hop_nhat([ck], CHU_KY), format_func=lambda x: CHU_KY_HIEN.get(x, x), key=k("ck"))

    f["tags"] = st.text_input("Kỹ năng / tags (cách nhau bằng dấu phẩy)", ", ".join(md.get("tags_list", [])), key=k("tags"))
    f["url"] = st.text_input("Đường dẫn tin (URL, duy nhất — để trống sẽ tự tạo)", md.get("url", ""), key=k("url"))
    return f


def tao_ban_ghi(f, ngay_goc=None):
    """Kiểm tra dữ liệu form và đổi sang dict đúng tên cột của bảng jobs. Trả về (bản ghi, danh sách lỗi)."""
    loi = []
    title, cong_ty = f["title"].strip(), f["company_name"].strip()
    if not title:
        loi.append("Tiêu đề không được để trống.")
    if not cong_ty:
        loi.append("Tên công ty không được để trống.")
    if not f["source"].strip():
        loi.append("Nguồn không được để trống.")
    url = f["url"].strip()
    if url and not url.lower().startswith(("http://", "https://")):
        loi.append("URL phải bắt đầu bằng http:// hoặc https://.")

    s_min, s_max = f["salary_min"] or None, f["salary_max"] or None
    if s_min and not s_max:
        s_max = s_min
    if s_max and not s_min:
        s_min = s_max
    if s_min and s_max and s_min > s_max:
        loi.append("Lương tối thiểu không được lớn hơn lương tối đa.")

    ds_dd, ds_tag = tach_phay(f["locations"]), tach_phay(f["tags"])
    d = f["publication_date"]
    # Giữ nguyên chuỗi ngày gốc (có giờ) nếu người dùng không đổi ngày.
    ngay_chuoi = ngay_goc if (ngay_goc and doc_ngay(ngay_goc) == d) else f"{d.isoformat()}T00:00:00"

    ban_ghi = {
        "source": f["source"].strip(), "title": title, "company_name": cong_ty,
        "category": f["category"].strip() or "Unknown", "category_group": f["category_group"],
        "job_type": f["job_type"], "publication_date": ngay_chuoi,
        "publication_year": d.year, "publication_month": d.month,
        "candidate_required_location": ", ".join(ds_dd) or None,
        "locations": ds_dd, "is_worldwide": f["is_worldwide"], "is_remote": f["is_remote"],
        "salary_min": s_min, "salary_max": s_max,
        "salary_currency": f["salary_currency"] if s_min else None,
        "salary_period": f["salary_period"] if s_min else None,
        "co_cong_bo_luong": bool(s_min),
        "tags": ds_tag, "so_tag": len(ds_tag), "url": url,
    }
    if s_min:
        khoang = f"{s_min:,.0f}" if s_min == s_max else f"{s_min:,.0f}-{s_max:,.0f}"
        ban_ghi["salary_raw"] = f"{khoang} {f['salary_currency']}/{f['salary_period']}"
    else:
        ban_ghi["salary_raw"] = None
    return ban_ghi, loi


def bao_loi_url_trung(loi_sqlite):
    return "URL (hoặc ID) này đã tồn tại trong CSDL. Hãy dùng URL khác." if "UNIQUE" in str(loi_sqlite).upper() else f"Lỗi CSDL: {loi_sqlite}"


def thanh_cong(noi_dung, them_moi=False):
    st.session_state["thong_bao"] = ("success", noi_dung)
    if them_moi:
        st.session_state["phien_them"] += 1  # đổi key form để các ô nhập được xóa trắng
    st.session_state["phien_bang"] += 1  # đổi key bảng để bỏ lựa chọn hàng cũ
    xoa_cache_du_lieu()
    st.rerun()


# ------------------------------------------------------------------ giao diện
che_do = st.radio("Chức năng", ["📋 Danh sách · Sửa · Xóa", "➕ Thêm tin mới"], horizontal=True,
                  label_visibility="collapsed", key="che_do")

with mo_csdl() as db:
    nhom_opts = hop_nhat(gia_tri_khac_nhau(db, "category_group"), NHOM_MAC_DINH)
    loai_opts = hop_nhat(gia_tri_khac_nhau(db, "job_type"), LOAI_MAC_DINH)
    tien_te_opts = hop_nhat(gia_tri_khac_nhau(db, "salary_currency"), list(TY_GIA_VE_USD))

    # ============================ THÊM
    if che_do.startswith("➕"):
        st.subheader("Thêm tin tuyển dụng mới")
        n_them = st.session_state["phien_them"]
        with st.form(f"form_them_{n_them}"):
            f = ve_form(f"them{n_them}", {"source": "Manual", "job_type": "Full-time"}, nhom_opts, loai_opts, tien_te_opts)
            gui = st.form_submit_button("Thêm tin", type="primary")
        if gui:
            ban_ghi, loi = tao_ban_ghi(f)
            if loi:
                for e in loi:
                    st.error(e)
            else:
                ban_ghi["id"] = f"manual_{uuid.uuid4().hex[:10]}"
                ban_ghi["url"] = ban_ghi["url"] or f"https://manual.local/jobs/{ban_ghi['id']}"
                try:
                    db.them_tin(ban_ghi, ghi_de_neu_trung=False)
                except sqlite3.IntegrityError as e:
                    st.error(bao_loi_url_trung(e))
                else:
                    thanh_cong(f"Đã thêm tin “{ban_ghi['title']}” (ID: {ban_ghi['id']}).", them_moi=True)

    # ============================ DANH SÁCH / SỬA / XÓA
    else:
        with st.expander("🔎 Tìm kiếm & lọc", expanded=True):
            c1, c2, c3 = st.columns(3)
            tu_khoa = c1.text_input("Từ khóa (tiêu đề, công ty, nhóm, tag)", key="loc_tukhoa")
            nhom = c2.selectbox("Nhóm vị trí", ["Tất cả", *nhom_opts], key="loc_nhom")
            loai = c3.selectbox("Hình thức", ["Tất cả", *loai_opts], key="loc_loai")
            c1, c2, c3 = st.columns(3)
            dia_diem = c1.text_input("Địa điểm", key="loc_dd")
            tag = c2.text_input("Kỹ năng / tag", key="loc_tag")
            nguon = c3.selectbox("Nguồn", ["Tất cả", *gia_tri_khac_nhau(db, "source")], key="loc_nguon")
            c1, c2, c3, c4 = st.columns(4)
            remote = c1.selectbox("Remote", ["Tất cả", "Có", "Không"], key="loc_remote")
            co_luong = c2.selectbox("Công bố lương", ["Tất cả", "Có", "Không"], key="loc_coluong")
            tien_te = c3.selectbox("Tiền tệ", ["Tất cả", *gia_tri_khac_nhau(db, "salary_currency")], key="loc_tt")
            luong_min = c4.number_input("Lương ≥ (theo đơn vị gốc)", 0.0, step=1000.0, format="%.0f", key="loc_luong")
            c1, c2, c3 = st.columns(3)
            sap_xep = c1.selectbox("Sắp xếp theo", list(SAP_XEP), key="loc_sx")
            giam_dan = c2.selectbox("Thứ tự", ["Giảm dần", "Tăng dần"], key="loc_thutu") == "Giảm dần"
            gioi_han = c3.selectbox("Số dòng tối đa", [20, 50, 100, 500], index=1, key="loc_gh")

        tri = {"Tất cả": None, "Có": True, "Không": False}
        ket_qua = db.tim_kiem_va_loc(
            tu_khoa=tu_khoa or None,
            source=None if nguon == "Tất cả" else nguon,
            category_group=None if nhom == "Tất cả" else nhom,
            job_type=None if loai == "Tất cả" else loai,
            location=dia_diem or None, tag=tag or None,
            is_remote=tri[remote], co_cong_bo_luong=tri[co_luong],
            luong_toi_thieu=luong_min if luong_min > 0 else None,
            tien_te=None if tien_te == "Tất cả" else tien_te,
            sap_xep_theo=SAP_XEP[sap_xep], giam_dan=giam_dan, limit=gioi_han,
        )
        tong = db.dem_so_tin()
        st.caption(f"Hiển thị **{len(ket_qua)}** tin khớp điều kiện (tối đa {gioi_han}) — tổng cộng {tong} tin trong CSDL.")

        if not ket_qua:
            st.info("Không có tin nào khớp bộ lọc.")
        else:
            bang = [{
                "ID": t["id"], "Tiêu đề": t["title"], "Công ty": t["company_name"], "Nhóm": t["category_group"],
                "Hình thức": t["job_type"], "Địa điểm": ", ".join(t["locations_list"]),
                "Lương": hien_luong(t), "Remote": "✓" if t["is_remote"] else "",
                "Ngày đăng": (t["publication_date"] or "")[:10], "Nguồn": t["source"],
            } for t in ket_qua]
            ids = [t["id"] for t in ket_qua]
            phien = st.session_state["phien_bang"]
            su_kien = st.dataframe(bang, hide_index=True, width="stretch", height=360,
                                   on_select="rerun", selection_mode="single-row", key=f"bang_{phien}")
            hang = su_kien.selection.rows if su_kien and su_kien.selection else []
            chon = st.selectbox("…hoặc chọn tin theo ID để xem / sửa / xóa", [KHONG_CHON, *ids],
                                format_func=lambda i: i if i == KHONG_CHON else f"{i} — {next(t['title'] for t in ket_qua if t['id'] == i)}",
                                key=f"chon_{phien}")
            job_id = ids[hang[0]] if hang and hang[0] < len(ids) else (None if chon == KHONG_CHON else chon)

            if job_id:
                tin = db.xem_theo_id(job_id)
                if not tin:
                    st.warning("Tin này không còn tồn tại (có thể đã bị xóa).")
                else:
                    st.divider()
                    st.subheader(f"Tin đang chọn: {tin['title']}")
                    st.caption(f"ID `{tin['id']}` · {tin['company_name']} · [Mở tin gốc]({tin['url']})")
                    tab_sua, tab_xoa = st.tabs(["✏️ Sửa", "🗑️ Xóa"])
                    with tab_sua:
                        with st.form(f"form_sua_{job_id}"):
                            f = ve_form(f"sua_{job_id}", tin, nhom_opts, loai_opts, tien_te_opts)
                            luu = st.form_submit_button("Lưu thay đổi", type="primary")
                        if luu:
                            ban_ghi, loi = tao_ban_ghi(f, ngay_goc=tin["publication_date"])
                            if not ban_ghi["url"]:
                                loi.append("URL không được để trống khi sửa.")
                            if loi:
                                for e in loi:
                                    st.error(e)
                            else:
                                try:
                                    ok = db.sua_tin(job_id, ban_ghi)
                                except sqlite3.IntegrityError as e:
                                    st.error(bao_loi_url_trung(e))
                                else:
                                    if ok:
                                        thanh_cong(f"Đã cập nhật tin “{ban_ghi['title']}”.")
                                    else:
                                        st.error("Không cập nhật được: tin không còn tồn tại.")
                    with tab_xoa:
                        st.warning(f"Bạn sắp xóa vĩnh viễn tin **{tin['title']}** ({tin['company_name']}). Thao tác không thể hoàn tác.")
                        dong_y = st.checkbox("Tôi xác nhận muốn xóa tin này", key=f"xacnhan_{job_id}")
                        if st.button("Xóa tin", type="primary", disabled=not dong_y, key=f"xoa_{job_id}"):
                            if db.xoa_tin(job_id):
                                thanh_cong(f"Đã xóa tin “{tin['title']}”.")
                            else:
                                st.error("Không xóa được: tin không còn tồn tại.")
