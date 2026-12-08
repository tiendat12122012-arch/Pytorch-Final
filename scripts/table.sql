PRAGMA foreign_keys = ON;

-- 1. Nguồn thu thập dữ liệu (Remotive, Himalayas, Jobicy, ...)
CREATE TABLE IF NOT EXISTS sources (
    source_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    source_name TEXT NOT NULL UNIQUE,
    source_type TEXT NOT NULL DEFAULT 'API'
);

-- 2. Danh mục & nhóm ngành nghề
CREATE TABLE IF NOT EXISTS categories (
    category_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    category_name  TEXT NOT NULL,
    category_group TEXT NOT NULL DEFAULT 'Other',
    UNIQUE (category_name, category_group)
);

-- 3. Bảng chính: Tin tuyển dụng
CREATE TABLE IF NOT EXISTS jobs (
    id                          TEXT PRIMARY KEY,
    source_id                   INTEGER NOT NULL,
    category_id                 INTEGER NOT NULL,
    title                       TEXT NOT NULL,
    company_name                TEXT NOT NULL,
    job_type                    TEXT NOT NULL DEFAULT 'Unknown',
    publication_date            TEXT,
    publication_year            INTEGER,
    publication_month           INTEGER,
    candidate_required_location TEXT,
    is_worldwide                INTEGER NOT NULL DEFAULT 0,
    is_remote                   INTEGER NOT NULL DEFAULT 0,
    salary_raw                  TEXT,
    salary_min                  REAL,
    salary_max                  REAL,
    salary_currency             TEXT,
    salary_period               TEXT,
    co_cong_bo_luong            INTEGER NOT NULL DEFAULT 0,
    url                         TEXT NOT NULL UNIQUE,
    FOREIGN KEY (source_id)   REFERENCES sources(source_id),
    FOREIGN KEY (category_id) REFERENCES categories(category_id)
);

-- 4. Danh mục kỹ năng / tags
CREATE TABLE IF NOT EXISTS skills (
    skill_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    skill_name TEXT NOT NULL UNIQUE
);

-- 5. Bảng trung gian N-N: Tin tuyển dụng - Kỹ năng
CREATE TABLE IF NOT EXISTS job_skills (
    job_id   TEXT NOT NULL,
    skill_id INTEGER NOT NULL,
    PRIMARY KEY (job_id, skill_id),
    FOREIGN KEY (job_id)   REFERENCES jobs(id)          ON DELETE CASCADE,
    FOREIGN KEY (skill_id) REFERENCES skills(skill_id) ON DELETE CASCADE
);

-- 6. Danh mục địa điểm làm việc
CREATE TABLE IF NOT EXISTS locations (
    location_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    location_name TEXT NOT NULL UNIQUE
);

-- 7. Bảng trung gian N-N: Tin tuyển dụng - Địa điểm
CREATE TABLE IF NOT EXISTS job_locations (
    job_id      TEXT NOT NULL,
    location_id INTEGER NOT NULL,
    PRIMARY KEY (job_id, location_id),
    FOREIGN KEY (job_id)      REFERENCES jobs(id)                ON DELETE CASCADE,
    FOREIGN KEY (location_id) REFERENCES locations(location_id) ON DELETE CASCADE
);

-- Chỉ mục phục vụ truy vấn
CREATE INDEX IF NOT EXISTS idx_jobs_source_id   ON jobs(source_id);
CREATE INDEX IF NOT EXISTS idx_jobs_category_id ON jobs(category_id);
CREATE INDEX IF NOT EXISTS idx_jobs_job_type    ON jobs(job_type);
CREATE INDEX IF NOT EXISTS idx_jobs_salary_max  ON jobs(salary_max);
CREATE INDEX IF NOT EXISTS idx_jobs_pub_date    ON jobs(publication_year, publication_month);

-- View tổng hợp phục vụ hiển thị & phân tích
CREATE VIEW IF NOT EXISTS v_jobs_full AS
SELECT
    j.id,
    s.source_name AS source,
    j.title,
    j.company_name,
    c.category_name AS category,
    c.category_group AS category_group,
    j.job_type,
    j.publication_date,
    j.candidate_required_location,
    COALESCE(
        (SELECT GROUP_CONCAT(l.location_name, '|')
         FROM job_locations jl
         JOIN locations l ON l.location_id = jl.location_id
         WHERE jl.job_id = j.id),
        'Unknown'
    ) AS locations,
    j.is_worldwide,
    j.is_remote,
    j.salary_raw,
    j.salary_min,
    j.salary_max,
    j.salary_currency,
    j.salary_period,
    j.co_cong_bo_luong,
    COALESCE(
        (SELECT GROUP_CONCAT(sk.skill_name, '|')
         FROM job_skills js
         JOIN skills sk ON sk.skill_id = js.skill_id
         WHERE js.job_id = j.id),
        ''
    ) AS tags,
    (SELECT COUNT(*) FROM job_skills js WHERE js.job_id = j.id) AS so_tag,
    j.url,
    j.publication_year,
    j.publication_month
FROM jobs j
JOIN sources s    ON s.source_id   = j.source_id
JOIN categories c ON c.category_id = j.category_id;
