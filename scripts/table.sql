IF OBJECT_ID('dbo.jobs', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.jobs (
        id                          NVARCHAR(255) PRIMARY KEY,
        source                      NVARCHAR(100) NOT NULL,
        title                       NVARCHAR(500) NOT NULL,
        company_name                NVARCHAR(300) NOT NULL,
        category                    NVARCHAR(200) NOT NULL DEFAULT 'Unknown',
        category_group              NVARCHAR(200) NOT NULL DEFAULT 'Other',
        job_type                    NVARCHAR(100) NOT NULL DEFAULT 'Unknown',
        publication_date            NVARCHAR(50)  NULL,
        candidate_required_location NVARCHAR(500) NULL,
        locations                   NVARCHAR(500) NOT NULL DEFAULT 'Unknown',
        is_worldwide                BIT NOT NULL DEFAULT 0,
        is_remote                   BIT NOT NULL DEFAULT 0,
        salary_raw                  NVARCHAR(255) NULL,
        salary_min                  FLOAT NULL,
        salary_max                  FLOAT NULL,
        salary_currency             NVARCHAR(20)  NULL,
        salary_period               NVARCHAR(20)  NULL,
        co_cong_bo_luong            BIT NOT NULL DEFAULT 0,
        tags                        NVARCHAR(MAX) NULL,
        so_tag                      INT NOT NULL DEFAULT 0,
        url                         NVARCHAR(850) NOT NULL UNIQUE,
        publication_year            INT NULL,
        publication_month           INT NULL
    );
END;
GO