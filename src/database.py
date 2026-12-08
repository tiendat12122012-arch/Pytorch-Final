import re
import sqlite3
from pathlib import Path

DB_MAC_DINH = Path(__file__).resolve().parent.parent / "data" / "tuyen_dung.db"
SCHEMA_SQL_MAC_DINH = Path(__file__).resolve().parent.parent / "scripts" / "table.sql"
COT_BANG_JOBS = [
    "id",
    "source_id",
    "category_id",
    "title",
    "company_name",
    "job_type",
    "publication_date",
    "publication_year",
    "publication_month",
    "candidate_required_location",
    "is_worldwide",
    "is_remote",
    "salary_raw",
    "salary_min",
    "salary_max",
    "salary_currency",
    "salary_period",
    "co_cong_bo_luong",
    "url",
]
COT_JOBS_DUOC_SUA = [c for c in COT_BANG_JOBS if c != "id"]
DANH_SACH_COT = [
    "id",
    "source",
    "title",
    "company_name",
    "category",
    "category_group",
    "job_type",
    "publication_date",
    "candidate_required_location",
    "locations",
    "is_worldwide",
    "is_remote",
    "salary_raw",
    "salary_min",
    "salary_max",
    "salary_currency",
    "salary_period",
    "co_cong_bo_luong",
    "tags",
    "so_tag",
    "url",
    "publication_year",
    "publication_month",
]

COT_DUOC_SUA = [c for c in DANH_SACH_COT if c != "id"]
COT_BOOL = {"is_worldwide", "is_remote", "co_cong_bo_luong"}
COT_SO_NGUYEN = {"so_tag", "publication_year", "publication_month"}
COT_SO_THUC = {"salary_min", "salary_max"}


def _chuyen_bool(gia_tri):
    if isinstance(gia_tri, bool):
        return 1 if gia_tri else 0
    if isinstance(gia_tri, (int, float)):
        return 1 if gia_tri != 0 else 0
    if isinstance(gia_tri, str):
        return 1 if gia_tri.strip().lower() in ("1", "true", "yes") else 0
    return 0


def _chuyen_chuoi_danh_sach(gia_tri):
    if gia_tri is None:
        return ""
    if isinstance(gia_tri, list):
        return "|".join(str(x).strip() for x in gia_tri if str(x).strip())
    return str(gia_tri).strip()


def _tach_nam_thang(ngay_dang):
    if not ngay_dang:
        return None, None
    m = re.match(r"^(\d{4})-(\d{2})", str(ngay_dang).strip())
    if not m:
        return None, None
    nam, thang = int(m.group(1)), int(m.group(2))
    if not (1 <= thang <= 12):
        thang = None
    return nam, thang


def chuyen_doi_tu_cleaner(ban_ghi: dict) -> dict:
    """Ánh xạ bản ghi từ cleaner.py / dataset_mau.json sang đúng tên cột của bảng jobs."""
    skills_val = ban_ghi.get("skills")
    tags_val = ban_ghi.get("tags")

    if isinstance(skills_val, list):
        tags_chuoi = "|".join(str(x).strip() for x in skills_val if str(x).strip())
        so_tag_val = ban_ghi.get("skill_count")
        if so_tag_val is None:
            so_tag_val = len([x for x in skills_val if str(x).strip()])
    elif isinstance(tags_val, list):
        tags_chuoi = "|".join(str(x).strip() for x in tags_val if str(x).strip())
        so_tag_val = ban_ghi.get("so_tag")
        if so_tag_val is None:
            so_tag_val = len([x for x in tags_val if str(x).strip()])
    else:
        tags_chuoi = str(tags_val).strip() if tags_val is not None else ""
        so_tag_val = ban_ghi.get("so_tag")
        if so_tag_val is None and ban_ghi.get("skill_count") is not None:
            so_tag_val = ban_ghi.get("skill_count")

    pub_date = ban_ghi.get("publication_date")
    nam, thang = _tach_nam_thang(pub_date)
    if ban_ghi.get("publication_year") is not None:
        nam = ban_ghi.get("publication_year")
    if ban_ghi.get("publication_month") is not None:
        thang = ban_ghi.get("publication_month")

    loc_val = ban_ghi.get("candidate_required_location")
    if loc_val in (None, ""):
        loc_val = ban_ghi.get("location")

    cur_val = ban_ghi.get("salary_currency")
    if cur_val in (None, ""):
        cur_val = ban_ghi.get("currency")

    s_min = ban_ghi.get("salary_min")
    if s_min is None:
        s_min = ban_ghi.get("min_salary")

    s_max = ban_ghi.get("salary_max")
    if s_max is None:
        s_max = ban_ghi.get("max_salary")

    co_luong = ban_ghi.get("co_cong_bo_luong")
    if co_luong is None:
        co_luong = ban_ghi.get("has_salary")

    return {
        "id": ban_ghi.get("id"),
        "source": ban_ghi.get("source"),
        "title": ban_ghi.get("title"),
        "company_name": ban_ghi.get("company_name"),
        "category": ban_ghi.get("category"),
        "category_group": ban_ghi.get("category_group"),
        "job_type": ban_ghi.get("job_type"),
        "publication_date": pub_date,
        "candidate_required_location": loc_val,
        "locations": ban_ghi.get("locations"),
        "is_worldwide": ban_ghi.get("is_worldwide"),
        "is_remote": ban_ghi.get("is_remote"),
        "salary_raw": ban_ghi.get("salary_raw"),
        "salary_min": s_min,
        "salary_max": s_max,
        "salary_currency": cur_val,
        "salary_period": ban_ghi.get("salary_period"),
        "co_cong_bo_luong": co_luong,
        "tags": tags_chuoi,
        "so_tag": so_tag_val,
        "url": ban_ghi.get("url"),
        "publication_year": nam,
        "publication_month": thang,
    }


def _chuan_hoa_dong(ban_ghi: dict) -> dict:
    dong = {}
    for cot in DANH_SACH_COT:
        gt = ban_ghi.get(cot)
        if cot in COT_BOOL:
            dong[cot] = _chuyen_bool(gt)
        elif cot in COT_SO_NGUYEN:
            if gt is None or gt == "" or (isinstance(gt, float) and gt != gt):
                dong[cot] = 0 if cot == "so_tag" else None
            else:
                dong[cot] = int(float(gt))
        elif cot in COT_SO_THUC:
            if gt is None or gt == "" or (isinstance(gt, float) and gt != gt):
                dong[cot] = None
            else:
                dong[cot] = float(gt)
        elif cot in ("tags", "locations"):
            chuoi = _chuyen_chuoi_danh_sach(gt)
            if not chuoi and cot == "locations":
                chuoi = "Unknown"
            dong[cot] = chuoi
        else:
            dong[cot] = str(gt).strip() if gt is not None else None
    return dong


def _dinh_dang_ket_qua(row: sqlite3.Row) -> dict:
    d = dict(row)
    for cot in COT_BOOL:
        d[cot] = bool(d[cot])
    d["tags_list"] = [t for t in (d.get("tags") or "").split("|") if t]
    d["locations_list"] = [x for x in (d.get("locations") or "").split("|") if x]
    return d


class QuanLyCSDLTuyenDung:
    def __init__(self, duong_dan_db=DB_MAC_DINH):
        self.duong_dan_db = Path(duong_dan_db)
        self.duong_dan_db.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.duong_dan_db)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON;")
        self.tao_bang()

    def tao_bang(self):
        # Nếu DB đang ở dạng 1 bảng phẳng cũ (chưa có cột source_id), tự động chuyển đổi sang 7 bảng
        da_co_jobs = self.conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'jobs'"
        ).fetchone()
        du_lieu_cu = []
        if da_co_jobs:
            cot_hien_tai = {r["name"] for r in self.conn.execute("PRAGMA table_info(jobs)")}
            if "source_id" not in cot_hien_tai:
                du_lieu_cu = [dict(r) for r in self.conn.execute("SELECT * FROM jobs")]
                with self.conn:
                    self.conn.execute("DROP TABLE jobs")

        sql_schema = SCHEMA_SQL_MAC_DINH.read_text(encoding="utf-8")
        with self.conn:
            self.conn.executescript(sql_schema)

        if du_lieu_cu:
            self.them_nhieu_tin(du_lieu_cu, ghi_de_neu_trung=True)

    @staticmethod
    def _tach_danh_sach(chuoi: str | None) -> list[str]:
        if not chuoi:
            return []
        ket_qua = []
        da_co = set()
        for x in str(chuoi).split("|"):
            val = x.strip()
            if val and val not in da_co:
                da_co.add(val)
                ket_qua.append(val)
        return ket_qua

    def _lay_hoac_tao_source_id(self, source_name: str, cache: dict[str, int] | None = None) -> int:
        ten = (source_name or "Unknown").strip() or "Unknown"
        if cache is not None and ten in cache:
            return cache[ten]
        loai = "RSS" if "we work remotely" in ten.lower() else ("Manual" if ten.lower() == "manual" else "API")
        self.conn.execute(
            "INSERT OR IGNORE INTO sources (source_name, source_type) VALUES (?, ?)",
            (ten, loai),
        )
        row = self.conn.execute(
            "SELECT source_id FROM sources WHERE source_name = ?",
            (ten,),
        ).fetchone()
        sid = int(row["source_id"])
        if cache is not None:
            cache[ten] = sid
        return sid

    def _lay_hoac_tao_category_id(
        self, category_name: str, category_group: str, cache: dict[tuple[str, str], int] | None = None
    ) -> int:
        cat = (category_name or "Unknown").strip() or "Unknown"
        grp = (category_group or "Other").strip() or "Other"
        key = (cat, grp)
        if cache is not None and key in cache:
            return cache[key]
        self.conn.execute(
            "INSERT OR IGNORE INTO categories (category_name, category_group) VALUES (?, ?)",
            (cat, grp),
        )
        row = self.conn.execute(
            "SELECT category_id FROM categories WHERE category_name = ? AND category_group = ?",
            (cat, grp),
        ).fetchone()
        cid = int(row["category_id"])
        if cache is not None:
            cache[key] = cid
        return cid

    def _dong_bo_skills_va_locations(
        self,
        job_id: str,
        tags_str: str | None,
        locations_str: str | None,
        skill_cache: dict[str, int] | None = None,
        loc_cache: dict[str, int] | None = None,
    ):
        self.conn.execute("DELETE FROM job_skills WHERE job_id = ?", (job_id,))
        for skill in self._tach_danh_sach(tags_str):
            if skill_cache is not None and skill in skill_cache:
                sk_id = skill_cache[skill]
            else:
                self.conn.execute("INSERT OR IGNORE INTO skills (skill_name) VALUES (?)", (skill,))
                sk_id = int(
                    self.conn.execute("SELECT skill_id FROM skills WHERE skill_name = ?", (skill,)).fetchone()["skill_id"]
                )
                if skill_cache is not None:
                    skill_cache[skill] = sk_id
            self.conn.execute(
                "INSERT OR IGNORE INTO job_skills (job_id, skill_id) VALUES (?, ?)",
                (job_id, sk_id),
            )

        self.conn.execute("DELETE FROM job_locations WHERE job_id = ?", (job_id,))
        cac_dia_diem = self._tach_danh_sach(locations_str) or ["Unknown"]
        for loc in cac_dia_diem:
            if loc_cache is not None and loc in loc_cache:
                loc_id = loc_cache[loc]
            else:
                self.conn.execute("INSERT OR IGNORE INTO locations (location_name) VALUES (?)", (loc,))
                loc_id = int(
                    self.conn.execute(
                        "SELECT location_id FROM locations WHERE location_name = ?", (loc,)
                    ).fetchone()["location_id"]
                )
                if loc_cache is not None:
                    loc_cache[loc] = loc_id
            self.conn.execute(
                "INSERT OR IGNORE INTO job_locations (job_id, location_id) VALUES (?, ?)",
                (job_id, loc_id),
            )

    def _chuan_bi_upsert(self, cac_dong: list[dict]) -> list[dict]:
        """Loại bỏ trùng lặp ID/URL trong lô và khớp ID cũ nếu URL đã tồn tại trong CSDL."""
        # 1. Lọc trùng trong lô (giữ bản ghi sau cùng nếu trùng ID hoặc URL)
        da_loc: list[dict] = []
        vi_tri_id: dict[str, int] = {}
        vi_tri_url: dict[str, int] = {}
        for dong in cac_dong:
            d = dict(dong)
            row_id = d["id"]
            row_url = d["url"]
            if row_id in vi_tri_id:
                idx = vi_tri_id[row_id]
                old_url = da_loc[idx]["url"]
                if old_url != row_url and row_url in vi_tri_url:
                    continue
                vi_tri_url.pop(old_url, None)
                da_loc[idx] = d
                vi_tri_url[row_url] = idx
            elif row_url in vi_tri_url:
                idx = vi_tri_url[row_url]
                old_id = da_loc[idx]["id"]
                vi_tri_id.pop(old_id, None)
                d["id"] = old_id
                da_loc[idx] = d
                vi_tri_id[old_id] = idx
            else:
                idx = len(da_loc)
                da_loc.append(d)
                vi_tri_id[row_id] = idx
                vi_tri_url[row_url] = idx

        # 2. Đối chiếu với CSDL hiện có để tránh lỗi UNIQUE constraint failed: jobs.url
        id_to_url: dict[str, str] = {}
        url_to_id: dict[str, str] = {}
        for existing_id, existing_url in self.conn.execute("SELECT id, url FROM jobs"):
            id_to_url[existing_id] = existing_url
            url_to_id[existing_url] = existing_id

        ket_qua: list[dict] = []
        pos_by_id: dict[str, int] = {}
        for d in da_loc:
            row_id = d["id"]
            row_url = d["url"]
            existing_id = url_to_id.get(row_url)

            if existing_id is not None and existing_id != row_id:
                if row_id not in id_to_url and existing_id not in pos_by_id:
                    # URL đã tồn tại dưới ID khác (ví dụ dữ liệu cũ có prefix nguồn) -> giữ ID cũ để cập nhật
                    d["id"] = existing_id
                    row_id = existing_id
                else:
                    # row_id đã tồn tại với URL khác, đồng thời row_url thuộc về existing_id
                    if existing_id in id_to_url:
                        self.conn.execute("DELETE FROM jobs WHERE id = ?", (existing_id,))
                        old_url_of_existing = id_to_url.pop(existing_id, None)
                        if old_url_of_existing is not None:
                            url_to_id.pop(old_url_of_existing, None)

            if row_id in pos_by_id:
                idx = pos_by_id[row_id]
                prev_url = ket_qua[idx]["url"]
                if prev_url != row_url:
                    url_to_id.pop(prev_url, None)
                ket_qua[idx] = d
            else:
                pos_by_id[row_id] = len(ket_qua)
                ket_qua.append(d)

            old_url = id_to_url.get(row_id)
            if old_url is not None and old_url != row_url:
                url_to_id.pop(old_url, None)
            id_to_url[row_id] = row_url
            url_to_id[row_url] = row_id

        return ket_qua

    def _chuan_bi_dong_jobs(
        self,
        dong: dict,
        source_cache: dict[str, int] | None = None,
        cat_cache: dict[tuple[str, str], int] | None = None,
    ) -> dict:
        row = dict(dong)
        row["source_id"] = self._lay_hoac_tao_source_id(row.get("source"), source_cache)
        row["category_id"] = self._lay_hoac_tao_category_id(
            row.get("category"), row.get("category_group"), cat_cache
        )
        return row

    # 1. THÊM
    def them_tin(self, ban_ghi: dict, ghi_de_neu_trung: bool = False) -> bool:
        dong = _chuan_hoa_dong(chuyen_doi_tu_cleaner(ban_ghi))
        dau_hoi = ", ".join(["?"] * len(COT_BANG_JOBS))
        cac_cot = ", ".join(COT_BANG_JOBS)
        with self.conn:
            if ghi_de_neu_trung:
                dong = self._chuan_bi_upsert([dong])[0]
                gan_lai = ", ".join(f"{c} = excluded.{c}" for c in COT_JOBS_DUOC_SUA)
                sql = f"INSERT INTO jobs ({cac_cot}) VALUES ({dau_hoi}) ON CONFLICT(id) DO UPDATE SET {gan_lai}"
            else:
                sql = f"INSERT INTO jobs ({cac_cot}) VALUES ({dau_hoi})"
            row_jobs = self._chuan_bi_dong_jobs(dong)
            self.conn.execute(sql, [row_jobs[c] for c in COT_BANG_JOBS])
            self._dong_bo_skills_va_locations(dong["id"], dong.get("tags"), dong.get("locations"))
        return True

    def them_nhieu_tin(self, danh_sach_tin: list[dict], ghi_de_neu_trung: bool = True) -> int:
        cac_dong = [_chuan_hoa_dong(chuyen_doi_tu_cleaner(tin)) for tin in danh_sach_tin]
        dau_hoi = ", ".join(["?"] * len(COT_BANG_JOBS))
        cac_cot = ", ".join(COT_BANG_JOBS)
        source_cache: dict[str, int] = {}
        cat_cache: dict[tuple[str, str], int] = {}
        skill_cache: dict[str, int] = {}
        loc_cache: dict[str, int] = {}

        with self.conn:
            if ghi_de_neu_trung:
                cac_dong = self._chuan_bi_upsert(cac_dong)
                gan_lai = ", ".join(f"{c} = excluded.{c}" for c in COT_JOBS_DUOC_SUA)
                sql = f"INSERT INTO jobs ({cac_cot}) VALUES ({dau_hoi}) ON CONFLICT(id) DO UPDATE SET {gan_lai}"
                cac_dong_jobs = [self._chuan_bi_dong_jobs(d, source_cache, cat_cache) for d in cac_dong]
                self.conn.executemany(sql, [[r[c] for c in COT_BANG_JOBS] for r in cac_dong_jobs])
                for d in cac_dong:
                    self._dong_bo_skills_va_locations(
                        d["id"], d.get("tags"), d.get("locations"), skill_cache, loc_cache
                    )
                return len(cac_dong)

            sql = f"INSERT OR IGNORE INTO jobs ({cac_cot}) VALUES ({dau_hoi})"
            da_them = 0
            for d in cac_dong:
                r = self._chuan_bi_dong_jobs(d, source_cache, cat_cache)
                cur = self.conn.execute(sql, [r[c] for c in COT_BANG_JOBS])
                if cur.rowcount > 0:
                    da_them += 1
                    self._dong_bo_skills_va_locations(
                        d["id"], d.get("tags"), d.get("locations"), skill_cache, loc_cache
                    )
        return da_them

    # 2. XEM
    def xem_theo_id(self, job_id: str) -> dict | None:
        cur = self.conn.execute("SELECT * FROM v_jobs_full WHERE id = ?", (job_id,))
        row = cur.fetchone()
        return _dinh_dang_ket_qua(row) if row else None

    def xem_danh_sach(self, limit: int = 20, offset: int = 0) -> list[dict]:
        sql = "SELECT * FROM v_jobs_full ORDER BY (publication_date IS NULL) ASC, publication_date DESC, id ASC LIMIT ? OFFSET ?"
        cur = self.conn.execute(sql, (limit, offset))
        return [_dinh_dang_ket_qua(r) for r in cur.fetchall()]

    def dem_so_tin(self) -> int:
        cur = self.conn.execute("SELECT COUNT(*) AS tong FROM jobs")
        row = cur.fetchone()
        return int(row["tong"]) if row else 0

    # 3. SỬA
    def sua_tin(self, job_id: str, thong_tin_moi: dict) -> bool:
        cap_nhat = {k: v for k, v in thong_tin_moi.items() if k in COT_DUOC_SUA}
        if not cap_nhat:
            return False
        hien_tai = self.xem_theo_id(job_id)
        if not hien_tai:
            return False

        mau = _chuan_hoa_dong({"id": job_id, **cap_nhat})
        cot_update: dict[str, object] = {}
        for cot in cap_nhat:
            if cot in COT_JOBS_DUOC_SUA:
                cot_update[cot] = mau[cot]

        with self.conn:
            if "source" in cap_nhat:
                cot_update["source_id"] = self._lay_hoac_tao_source_id(mau["source"])
            if "category" in cap_nhat or "category_group" in cap_nhat:
                cat_val = mau["category"] if "category" in cap_nhat else hien_tai["category"]
                grp_val = mau["category_group"] if "category_group" in cap_nhat else hien_tai["category_group"]
                cot_update["category_id"] = self._lay_hoac_tao_category_id(cat_val, grp_val)

            if cot_update:
                set_sql = ", ".join(f"{cot} = ?" for cot in cot_update)
                tham_so = list(cot_update.values()) + [job_id]
                self.conn.execute(f"UPDATE jobs SET {set_sql} WHERE id = ?", tham_so)

            if "tags" in cap_nhat or "locations" in cap_nhat:
                tags_val = mau["tags"] if "tags" in cap_nhat else hien_tai["tags"]
                locs_val = mau["locations"] if "locations" in cap_nhat else hien_tai["locations"]
                self._dong_bo_skills_va_locations(job_id, tags_val, locs_val)
        return True

    # 4. XÓA
    def xoa_tin(self, job_id: str) -> bool:
        with self.conn:
            cur = self.conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
        return cur.rowcount > 0

    # 5. TÌM KIẾM VÀ LỌC ĐA ĐIỀU KIỆN
    def tim_kiem_va_loc(
        self,
        tu_khoa: str | None = None,
        source: str | None = None,
        category_group: str | None = None,
        job_type: str | None = None,
        location: str | None = None,
        tag: str | None = None,
        is_remote: bool | None = None,
        co_cong_bo_luong: bool | None = None,
        luong_toi_thieu: float | None = None,
        tien_te: str | None = None,
        sap_xep_theo: str = "publication_date",
        giam_dan: bool = True,
        limit: int = 50,
    ) -> list[dict]:
        dieu_kien = []
        tham_so = []

        if tu_khoa and tu_khoa.strip():
            for tu in tu_khoa.strip().lower().split():
                mau = f"%{tu}%"
                dieu_kien.append(
                    """(
                        LOWER(COALESCE(title, '')) LIKE ?
                        OR LOWER(COALESCE(company_name, '')) LIKE ?
                        OR LOWER(COALESCE(category, '')) LIKE ?
                        OR LOWER(COALESCE(category_group, '')) LIKE ?
                        OR LOWER(COALESCE(tags, '')) LIKE ?
                    )"""
                )
                tham_so.extend([mau] * 5)

        if source and source.strip():
            dieu_kien.append("LOWER(source) = LOWER(?)")
            tham_so.append(source.strip())

        if category_group and category_group.strip():
            dieu_kien.append("LOWER(category_group) = LOWER(?)")
            tham_so.append(category_group.strip())

        if job_type and job_type.strip():
            dieu_kien.append("LOWER(job_type) = LOWER(?)")
            tham_so.append(job_type.strip())

        if location and location.strip():
            mau_loc = f"%{location.strip().lower()}%"
            dieu_kien.append("(LOWER(COALESCE(locations, '')) LIKE ? OR LOWER(COALESCE(candidate_required_location, '')) LIKE ?)")
            tham_so.extend([mau_loc, mau_loc])

        if tag and tag.strip():
            dieu_kien.append("LOWER(COALESCE(tags, '')) LIKE ?")
            tham_so.append(f"%{tag.strip().lower()}%")

        if is_remote is not None:
            dieu_kien.append("is_remote = ?")
            tham_so.append(1 if is_remote else 0)

        if co_cong_bo_luong is not None:
            dieu_kien.append("co_cong_bo_luong = ?")
            tham_so.append(1 if co_cong_bo_luong else 0)

        if tien_te and tien_te.strip():
            dieu_kien.append("UPPER(COALESCE(salary_currency, '')) = UPPER(?)")
            tham_so.append(tien_te.strip())

        if luong_toi_thieu is not None:
            dieu_kien.append("COALESCE(salary_max, salary_min) >= ?")
            tham_so.append(float(luong_toi_thieu))

        where_sql = f"WHERE {' AND '.join(dieu_kien)}" if dieu_kien else ""
        cot_hop_le = {"publication_date", "salary_max", "salary_min", "so_tag", "title", "company_name"}
        cot_sx = sap_xep_theo if sap_xep_theo in cot_hop_le else "publication_date"
        chieu = "DESC" if giam_dan else "ASC"

        sql = f"SELECT * FROM v_jobs_full {where_sql} ORDER BY ({cot_sx} IS NULL) ASC, {cot_sx} {chieu}, id ASC LIMIT ?"
        tham_so.append(limit)
        cur = self.conn.execute(sql, tham_so)
        return [_dinh_dang_ket_qua(r) for r in cur.fetchall()]

    def dong_ket_noi(self):
        self.conn.close()