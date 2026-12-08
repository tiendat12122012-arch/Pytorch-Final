# cleaner.py - Module lam sach du lieu, tach ky nang, chuan hoa luong va upsert chong trung lap

import re
import json
import os
import hashlib
from typing import List, Dict, Any, Optional, Tuple


# Ty gia quy doi tham chieu ve USD (dung de quy doi luong ve cung mat bang so sanh)
TY_GIA_VE_USD = {
    "USD": 1.0,
    "EUR": 1.08,
    "GBP": 1.27,
    "CAD": 0.72,
    "AUD": 0.65,
    "CHF": 1.13,
    "SGD": 0.74,
    "JPY": 0.0065,
    "SEK": 0.095,
    "HUF": 0.0026,
    "PLN": 0.25,
    "INR": 0.012,
    "VND": 1.0 / 25400.0,
}
TY_GIA_USD_VND = 25400.0

# Danh sach ky nang CNTT pho bien de quet tu mo ta cong viec (Skills Extraction)
TU_DIEN_KY_NANG = [
    ("Python", r"\bpython\b"),
    ("SQL", r"\bsql\b|\bpostgresql\b|\bmysql\b|\bsqlite\b|\bmssql\b"),
    ("Java", r"\bjava\b(?!script)"),
    ("JavaScript", r"\bjavascript\b|\bjs\b"),
    ("TypeScript", r"\btypescript\b|\bts\b"),
    ("React", r"\breact(?:\.js|js| native)?\b"),
    ("Node.js", r"\bnode(?:\.js|js)?\b"),
    ("Angular", r"\bangular\b"),
    ("Vue.js", r"\bvue(?:\.js|js)?\b"),
    ("AI", r"\bai\b|\bartificial intelligence\b|\bgenerative ai\b|\bllm\b"),
    ("Machine Learning", r"\bmachine learning\b|\bdeep learning\b|\bml\b"),
    ("Data Science", r"\bdata science\b|\bdata analytics\b|\bdata engineer\b"),
    ("FastAPI", r"\bfastapi\b"),
    ("Django", r"\bdjango\b"),
    ("Flask", r"\bflask\b"),
    ("Docker", r"\bdocker\b"),
    ("Kubernetes", r"\bkubernetes\b|\bk8s\b"),
    ("AWS", r"\baws\b|\bamazon web services\b"),
    ("Azure", r"\bazure\b"),
    ("GCP", r"\bgcp\b|\bgoogle cloud\b"),
    ("Git", r"\bgit\b|\bgithub\b|\bgitlab\b"),
    ("Linux", r"\blinux\b|\bubuntu\b"),
    ("C++", r"c\+\+"),
    ("C#", r"c#|\.net\b"),
    ("Go", r"\bgolang\b|\bgo\b"),
    ("PHP", r"\bphp\b|\blaravel\b"),
    ("Rust", r"\brust\b"),
    ("Pandas", r"\bpandas\b|\bnumpy\b"),
    ("Spark", r"\bspark\b|\bpyspark\b"),
    ("Power BI", r"\bpower\s?bi\b"),
    ("Tableau", r"\btableau\b"),
    ("Excel", r"\bexcel\b"),
    ("REST API", r"\brest\s?api\b|\bgraphql\b"),
]


def bo_the_html(van_ban: str) -> str:
    """Loai bo cac the HTML va khoang trang thua trong mo ta cong viec."""
    if not van_ban:
        return ""
    sach = re.sub(r"<[^>]+>", " ", str(van_ban))
    return re.sub(r"\s+", " ", sach).strip()


def extract_skills(description: str = "", title: str = "", existing_tags: Any = None) -> List[str]:
    """
    Tach ky nang (Skills Extraction) tu mo ta cong viec, tieu de va tags co san.
    Tra ve danh sach ky nang da loai trung lap.
    """
    ket_qua: List[str] = []
    da_co = set()

    # 1. Giu lai cac tags co san neu hop le
    if isinstance(existing_tags, str):
        raw_tags = [t.strip() for t in re.split(r"[|,;]", existing_tags) if t.strip()]
    elif isinstance(existing_tags, list):
        raw_tags = [str(t).strip() for t in existing_tags if str(t).strip()]
    else:
        raw_tags = []

    for tag in raw_tags:
        key = tag.lower()
        if key not in da_co and len(tag) <= 40:
            da_co.add(key)
            ket_qua.append(tag)

    # 2. Quet bo sung ky nang tu mo ta cong viec va tieu de
    noi_dung = f"{title} {bo_the_html(description)}".lower()
    if noi_dung.strip():
        for ten_chuan, pattern in TU_DIEN_KY_NANG:
            if re.search(pattern, noi_dung, flags=re.IGNORECASE):
                if ten_chuan.lower() not in da_co:
                    da_co.add(ten_chuan.lower())
                    ket_qua.append(ten_chuan)

    return ket_qua


def _chuyen_so_luong(chuoi_so: str) -> Optional[float]:
    """Chuyen chuoi so (co the co k, tr, trieu, dau phay) thanh float."""
    if not chuoi_so:
        return None
    s = chuoi_so.strip().lower().replace(",", "").replace(" ", "")
    he_so = 1.0
    if s.endswith("k"):
        he_so = 1000.0
        s = s[:-1]
    elif s.endswith("tr"):
        he_so = 1_000_000.0
        s = s[:-2]
    elif s.endswith("m"):
        he_so = 1_000_000.0
        s = s[:-1]
    try:
        return float(s) * he_so
    except ValueError:
        return None


def _nhan_dien_tien_te(chuoi: str, mac_dinh: str = "USD") -> str:
    s = (chuoi or "").upper()
    if "VND" in s or "VNĐ" in s or "Đ" in s or "TR" in s:
        return "VND"
    if "EUR" in s or "€" in s:
        return "EUR"
    if "GBP" in s or "£" in s:
        return "GBP"
    if "CAD" in s or "C$" in s:
        return "CAD"
    if "AUD" in s or "A$" in s:
        return "AUD"
    if "HUF" in s:
        return "HUF"
    if "SEK" in s:
        return "SEK"
    if "SGD" in s:
        return "SGD"
    if "JPY" in s or "¥" in s:
        return "JPY"
    if "USD" in s or "$" in s:
        return "USD"
    return mac_dinh


def _nhan_dien_chu_ky(chuoi: str, luong_tham_chieu: Optional[float], tien_te: str) -> str:
    s = (chuoi or "").lower()
    if any(w in s for w in ["hour", "/hr", "/h", "gio"]):
        return "hour"
    if any(w in s for w in ["month", "/mo", "thang"]):
        return "month"
    if any(w in s for w in ["year", "annual", "/yr", "nam"]):
        return "year"
    # Suy luan hop ly neu chuoi khong ghi ro chu ky
    if luong_tham_chieu is not None:
        if tien_te == "VND":
            return "month" if luong_tham_chieu < 300_000_000 else "year"
        if luong_tham_chieu < 300:
            return "hour"
        if luong_tham_chieu < 15000:
            return "month"
    return "year"


def normalize_salary(
    salary_raw: str = "",
    min_salary: Optional[float] = None,
    max_salary: Optional[float] = None,
    currency: str = "",
    period: str = "",
) -> Dict[str, Any]:
    """
    Chuan hoa muc luong:
    - Tach min_salary, max_salary (so thuc)
    - Xac dinh don vi tien te va chu ky (hour/month/year)
    - Quy doi ve USD/nam va VND/thang de thong ke, so sanh dong nhat
    """
    raw_clean = re.sub(r"\s+", " ", str(salary_raw or "")).strip()

    # Chuyen kieu min/max neu co san
    try:
        s_min = float(min_salary) if min_salary not in (None, "") else None
    except (ValueError, TypeError):
        s_min = None
    try:
        s_max = float(max_salary) if max_salary not in (None, "") else None
    except (ValueError, TypeError):
        s_max = None

    # Neu chua co so min/max thi boc tach tu chuoi salary_raw
    if s_min is None and s_max is None and raw_clean:
        matches = re.findall(r"\d+(?:[.,]\d+)?\s*(?:k|tr|m)?", raw_clean, flags=re.IGNORECASE)
        cac_so = [v for v in (_chuyen_so_luong(m) for m in matches) if v is not None and v > 0]
        if len(cac_so) >= 2:
            s_min, s_max = min(cac_so[0], cac_so[1]), max(cac_so[0], cac_so[1])
        elif len(cac_so) == 1:
            s_min = s_max = cac_so[0]

    if s_min is not None and s_max is None:
        s_max = s_min
    if s_max is not None and s_min is None:
        s_min = s_max

    if s_min is None and s_max is None:
        return {
            "salary_raw": raw_clean,
            "min_salary": None,
            "max_salary": None,
            "currency": "",
            "salary_period": "",
            "min_salary_usd": None,
            "max_salary_usd": None,
            "min_salary_vnd": None,
            "max_salary_vnd": None,
            "has_salary": False,
        }

    tien_te = (currency or "").strip().upper() or _nhan_dien_tien_te(raw_clean, "USD")
    chu_ky = (period or "").strip().lower() or _nhan_dien_chu_ky(raw_clean, s_max or s_min, tien_te)

    # Quy doi ve muc nam -> USD/nam va VND/thang
    he_so_nam = {"hour": 2080.0, "month": 12.0, "year": 1.0}.get(chu_ky, 1.0)
    ty_gia = TY_GIA_VE_USD.get(tien_te, 1.0)

    min_usd_nam = round(s_min * he_so_nam * ty_gia, 2) if s_min is not None else None
    max_usd_nam = round(s_max * he_so_nam * ty_gia, 2) if s_max is not None else None
    min_vnd_thang = round((min_usd_nam / 12.0) * TY_GIA_USD_VND) if min_usd_nam is not None else None
    max_vnd_thang = round((max_usd_nam / 12.0) * TY_GIA_USD_VND) if max_usd_nam is not None else None

    return {
        "salary_raw": raw_clean,
        "min_salary": s_min,
        "max_salary": s_max,
        "currency": tien_te,
        "salary_period": chu_ky,
        "min_salary_usd": min_usd_nam,
        "max_salary_usd": max_usd_nam,
        "min_salary_vnd": min_vnd_thang,
        "max_salary_vnd": max_vnd_thang,
        "has_salary": True,
    }


def _tao_id_duy_nhat(ban_ghi: Dict[str, Any]) -> str:
    """Tao ID on dinh de phuc vu co che upsert chong trung lap."""
    raw_id = ban_ghi.get("id")
    if raw_id not in (None, ""):
        return str(raw_id).strip()
    chuoi_goc = f"{ban_ghi.get('source', '')}|{ban_ghi.get('url', '')}|{ban_ghi.get('title', '')}|{ban_ghi.get('company_name', '')}"
    return "job_" + hashlib.md5(chuoi_goc.encode("utf-8")).hexdigest()[:12]


def clean_job(ban_ghi: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Lam sach va chuan hoa 1 ban ghi tuyen dung ve cau truc thong nhat."""
    if not isinstance(ban_ghi, dict):
        return None

    # Ho tro ca ban ghi tho tu scraper.py (co selected_attributes) lan ban ghi da phang
    if "selected_attributes" in ban_ghi and isinstance(ban_ghi["selected_attributes"], dict):
        nguon = ban_ghi.get("source") or "Unknown"
        attr = ban_ghi["selected_attributes"]
        raw = ban_ghi.get("raw_data") or {}
        src = {**raw, **attr, "source": nguon}
    else:
        src = ban_ghi

    tieu_de = bo_the_html(src.get("tieu_de") or src.get("title") or "")
    if not tieu_de:
        return None

    cong_ty = bo_the_html(src.get("ten_cong_ty") or src.get("company_name") or src.get("company") or "Unknown")
    danh_muc = bo_the_html(src.get("danh_muc") or src.get("category") or "Software Development")
    nhom_danh_muc = bo_the_html(src.get("nhom_danh_muc") or src.get("category_group") or "IT & Software")
    loai_cv = bo_the_html(src.get("loai_cong_viec") or src.get("job_type") or "Full-time")
    ngay_dang = str(src.get("ngay_dang") or src.get("publication_date") or "").strip()
    dia_diem = bo_the_html(src.get("dia_diem") or src.get("candidate_required_location") or src.get("location") or "Worldwide")
    duong_dan = str(src.get("duong_dan") or src.get("url") or "").strip()
    nguon = str(src.get("nguon") or src.get("source") or "Remotive").strip()
    mo_ta = str(src.get("description") or "")

    # Tach va chuan hoa danh sach dia diem
    cac_dia_diem = src.get("cac_dia_diem") or src.get("locations") or []
    if isinstance(cac_dia_diem, str):
        cac_dia_diem = [d.strip() for d in cac_dia_diem.split("|") if d.strip()]
    elif not isinstance(cac_dia_diem, list):
        cac_dia_diem = []

    # Chuan hoa luong + quy doi USD/VND
    luong_info = normalize_salary(
        salary_raw=src.get("muc_luong") or src.get("salary_raw") or src.get("salary") or "",
        min_salary=src.get("min_salary") if src.get("min_salary") is not None else (src.get("luong_min") if src.get("luong_min") is not None else src.get("salary_min")),
        max_salary=src.get("max_salary") if src.get("max_salary") is not None else (src.get("luong_max") if src.get("luong_max") is not None else src.get("salary_max")),
        currency=src.get("currency") or src.get("tien_te") or src.get("salary_currency") or "",
        period=src.get("salary_period") or src.get("chu_ky_luong") or "",
    )

    # Tach ky nang tu description + tags
    tags_goc = src.get("skills") if src.get("skills") is not None else (src.get("ky_nang") if src.get("ky_nang") is not None else src.get("tags", []))
    skills = extract_skills(description=mo_ta, title=tieu_de, existing_tags=tags_goc)

    ma_tin = _tao_id_duy_nhat({"id": src.get("id"), "source": nguon, "url": duong_dan, "title": tieu_de, "company_name": cong_ty})

    return {
        "id": ma_tin,
        "source": nguon,
        "title": tieu_de,
        "company_name": cong_ty,
        "category": danh_muc,
        "category_group": nhom_danh_muc,
        "job_type": loai_cv,
        "publication_date": ngay_dang,
        "location": dia_diem,
        "locations": cac_dia_diem,
        "is_remote": bool(src.get("is_remote") if "is_remote" in src else src.get("la_remote", True)),
        "is_worldwide": bool(src.get("is_worldwide") if "is_worldwide" in src else src.get("toan_cau", False)),
        "salary_raw": luong_info["salary_raw"],
        "min_salary": luong_info["min_salary"],
        "max_salary": luong_info["max_salary"],
        "currency": luong_info["currency"],
        "salary_period": luong_info["salary_period"],
        "min_salary_usd": luong_info["min_salary_usd"],
        "max_salary_usd": luong_info["max_salary_usd"],
        "min_salary_vnd": luong_info["min_salary_vnd"],
        "max_salary_vnd": luong_info["max_salary_vnd"],
        "has_salary": luong_info["has_salary"],
        "skills": skills,
        "skill_count": len(skills),
        "url": duong_dan,
    }


def clean_all_jobs(danh_sach_tho: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Lam sach danh sach tin va loai bo cac ban ghi trung lap theo ID va URL."""
    ket_qua = []
    da_co_id = set()
    da_co_url = set()
    for item in danh_sach_tho:
        tin_sach = clean_job(item)
        if not tin_sach:
            continue
        job_id = tin_sach["id"]
        job_url = tin_sach.get("url") or ""
        if job_id in da_co_id or job_url in da_co_url:
            continue
        da_co_id.add(job_id)
        da_co_url.add(job_url)
        ket_qua.append(tin_sach)
    return ket_qua


def upsert_jobs_json(new_jobs: List[Dict[str, Any]], json_path: str = "data.json") -> Dict[str, int]:
    """
    Co che nap du lieu moi chong trung lap (Upsert) vao file JSON:
    - Neu ID da ton tai -> cap nhat thong tin moi nhat
    - Neu ID chua co -> them moi vao tap du lieu
    """
    existing: List[Dict[str, Any]] = []
    if os.path.exists(json_path):
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                raw = json.load(f)
                if isinstance(raw, list):
                    existing = raw
        except (json.JSONDecodeError, OSError):
            existing = []

    index_map: Dict[str, Dict[str, Any]] = {}
    for item in existing:
        cleaned = clean_job(item)
        if cleaned:
            index_map[cleaned["id"]] = cleaned

    inserted = 0
    updated = 0
    for item in new_jobs:
        cleaned = clean_job(item)
        if not cleaned:
            continue
        job_id = cleaned["id"]
        if job_id in index_map:
            index_map[job_id] = cleaned
            updated += 1
        else:
            index_map[job_id] = cleaned
            inserted += 1

    final_list = list(index_map.values())
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(final_list, f, ensure_ascii=False, indent=2)

    return {"inserted": inserted, "updated": updated, "total": len(final_list)}
