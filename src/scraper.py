# scraper.py - Module thu thap du lieu tuyen dung IT tu 7 nguon Web/API

import json
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}
TIMEOUT = (10, 30)

# Gioi han so trang moi lan cao de tranh bi chan IP (rate limit)
MAX_PAGES_JOBICY = 5
MAX_PAGES_HIMALAYAS = 5
MAX_PAGES_ARBEITNOW = 5


def get_json(url, params=None):
    """Gui HTTP GET va tra ve du lieu JSON."""
    response = requests.get(url, headers=HEADERS, params=params, timeout=TIMEOUT)
    response.raise_for_status()
    return response.json()


def get_xml(url):
    """Gui HTTP GET va phan tich du lieu XML/RSS."""
    response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    response.raise_for_status()
    return ET.fromstring(response.content)


def lay_gia_tri(data, *keys):
    """Lay gia tri dau tien khac rong theo danh sach key uu tien."""
    if not isinstance(data, dict):
        return ""
    for key in keys:
        value = data.get(key)
        if value is not None and value != "":
            return value
    return ""


def trich_xuat_thuoc_tinh(job):
    """Trich xuat cac thuoc tinh co ban tu ban ghi tho cua tung nguon."""
    return {
        "id": lay_gia_tri(job, "id", "guid", "slug", "url"),
        "title": lay_gia_tri(job, "title", "job_title", "position", "name"),
        "company": lay_gia_tri(job, "company_name", "company", "employer", "companyName"),
        "category": lay_gia_tri(job, "category", "categories", "job_category"),
        "job_type": lay_gia_tri(job, "job_type", "jobType", "employment_type", "employmentType", "type"),
        "location": lay_gia_tri(job, "candidate_required_location", "location", "locations", "city", "country", "place"),
        "salary": lay_gia_tri(job, "salary", "salary_range", "salaryRange", "salary_min", "salary_max", "compensation"),
        "publication_date": lay_gia_tri(job, "publication_date", "date", "posted_date", "postedAt", "created_at", "createdAt", "pubDate"),
        "tags": lay_gia_tri(job, "tags", "skills", "keywords"),
        "description": lay_gia_tri(job, "description", "job_description", "jobDescription", "content"),
        "url": lay_gia_tri(job, "url", "job_url", "link", "apply_url", "application_url")
    }


def dong_goi_ban_ghi(source, job):
    """Dong goi ban ghi kem ten nguon va du lieu tho."""
    return {
        "source": source,
        "selected_attributes": trich_xuat_thuoc_tinh(job),
        "raw_data": job
    }


def lay_remotive():
    url = "https://remotive.com/api/remote-jobs"
    data = get_json(url)
    jobs = data.get("jobs", [])
    return [dong_goi_ban_ghi("Remotive", job) for job in jobs]


def lay_jobicy():
    url = "https://jobicy.com/api/v2/remote-jobs"
    ket_qua = []
    cursor = None
    da_dung = set()

    for _ in range(MAX_PAGES_JOBICY):
        params = {"count": 50}
        if cursor:
            params["cursor"] = cursor

        data = get_json(url, params)
        jobs = data.get("jobs", [])
        if not jobs:
            break

        ket_qua.extend([dong_goi_ban_ghi("Jobicy", job) for job in jobs])
        next_cursor = data.get("nextCursor") or data.get("next_cursor")
        if not next_cursor or str(next_cursor) in da_dung:
            break

        da_dung.add(str(next_cursor))
        cursor = next_cursor
        time.sleep(1)

    return ket_qua


def lay_remoteok():
    url = "https://remoteok.com/api"
    data = get_json(url)
    jobs = data[1:] if isinstance(data, list) else data.get("jobs", [])
    return [dong_goi_ban_ghi("Remote OK", job) for job in jobs if isinstance(job, dict)]


def lay_workingnomads():
    url = "https://www.workingnomads.com/api/exposed_jobs/"
    data = get_json(url)
    if isinstance(data, list):
        jobs = data
    elif isinstance(data, dict):
        jobs = data.get("jobs", [])
    else:
        jobs = []
    return [dong_goi_ban_ghi("Working Nomads", job) for job in jobs if isinstance(job, dict)]


def lay_arbeitnow():
    url = "https://www.arbeitnow.com/api/job-board-api"
    ket_qua = []

    for page in range(1, MAX_PAGES_ARBEITNOW + 1):
        try:
            data = get_json(url, {"page": page})
        except requests.exceptions.HTTPError as e:
            if e.response is not None and e.response.status_code == 429:
                break
            raise

        jobs = data.get("data", [])
        if not jobs:
            break

        ket_qua.extend([dong_goi_ban_ghi("Arbeitnow", job) for job in jobs])
        if not data.get("links", {}).get("next"):
            break
        time.sleep(1)

    return ket_qua


def lay_himalayas():
    url = "https://himalayas.app/jobs/api"
    ket_qua = []
    cursor = None
    da_dung = set()

    for _ in range(MAX_PAGES_HIMALAYAS):
        params = {"limit": 20}
        if cursor:
            params["cursor"] = cursor

        data = get_json(url, params)
        jobs = data.get("jobs", [])
        if not jobs:
            break

        ket_qua.extend([dong_goi_ban_ghi("Himalayas", job) for job in jobs])
        next_cursor = data.get("nextCursor") or data.get("next_cursor")
        if not next_cursor or str(next_cursor) in da_dung:
            break

        da_dung.add(str(next_cursor))
        cursor = next_cursor
        time.sleep(1)

    return ket_qua


def lay_weworkremotely():
    url = "https://weworkremotely.com/remote-jobs.rss"
    root = get_xml(url)
    ket_qua = []

    for item in root.findall(".//item"):
        job = {child.tag: child.text for child in item}
        ket_qua.append(dong_goi_ban_ghi("We Work Remotely", job))

    return ket_qua


def thu_thap_tat_ca_nguon(luu_file=None):
    """Chay song song thu thap du lieu tu 7 nguon va tra ve danh sach ban ghi tho."""
    danh_sach_nguon = [
        ("Remotive", lay_remotive),
        ("Jobicy", lay_jobicy),
        ("Remote OK", lay_remoteok),
        ("Working Nomads", lay_workingnomads),
        ("Arbeitnow", lay_arbeitnow),
        ("Himalayas", lay_himalayas),
        ("We Work Remotely", lay_weworkremotely),
    ]

    tat_ca = []
    thong_ke = {}

    with ThreadPoolExecutor(max_workers=7) as executor:
        futures = {executor.submit(func): ten for ten, func in danh_sach_nguon}
        for future in as_completed(futures):
            ten_nguon = futures[future]
            try:
                du_lieu = future.result()
                tat_ca.extend(du_lieu)
                thong_ke[ten_nguon] = len(du_lieu)
                print(f"-> {ten_nguon}: {len(du_lieu)} tin")
            except Exception as e:
                thong_ke[ten_nguon] = 0
                print(f"-> {ten_nguon}: loi ket noi ({e})")

    if luu_file and tat_ca:
        with open(luu_file, "w", encoding="utf-8") as f:
            json.dump(tat_ca, f, ensure_ascii=False, indent=2)

    return tat_ca, thong_ke


if __name__ == "__main__":
    du_lieu, tk = thu_thap_tat_ca_nguon()
    print(f"Tong cong thu thap duoc: {len(du_lieu)} tin.")
