DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ifsi_app') THEN
    CREATE ROLE ifsi_app LOGIN PASSWORD 'admin';
  END IF;
END$$;


DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE p.proname = 'set_updated_at' AND n.nspname = 'public'
  ) THEN
    CREATE FUNCTION public.set_updated_at() RETURNS trigger
    LANGUAGE plpgsql AS $BODY$
    BEGIN
      NEW.updated_at := NOW();
      RETURN NEW;
    END;
    $BODY$;
  END IF;
END$$;


-- Schemas
DO $$
DECLARE
  s text;
BEGIN
  FOREACH s IN ARRAY ARRAY[
    'public','auth','content','core','academics','learning','media',
    'comms','news','ai','revision','analytics','training' , 'anatomy'
  ]
  LOOP
    BEGIN
      EXECUTE format('CREATE SCHEMA IF NOT EXISTS %I', s);
    EXCEPTION
      WHEN invalid_schema_name THEN
        NULL;
    END;
  END LOOP;
END $$;

-- Extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp" WITH SCHEMA public;
CREATE EXTENSION IF NOT EXISTS pgcrypto      WITH SCHEMA public;
CREATE EXTENSION IF NOT EXISTS unaccent      WITH SCHEMA public;
CREATE EXTENSION IF NOT EXISTS pg_trgm       WITH SCHEMA public;




-- =========================
-- AUTH SCHEMA (RBAC + sessions) -- canonical for auth layer
-- =========================
CREATE SCHEMA IF NOT EXISTS auth;

-- Users
CREATE TABLE IF NOT EXISTS auth.users (
  id SERIAL PRIMARY KEY,
  email VARCHAR(255) UNIQUE NOT NULL,
  password_hash TEXT NOT NULL,
  first_name VARCHAR(100),
  last_name  VARCHAR(100),
  pseudo     VARCHAR(100) UNIQUE,
  phone_number VARCHAR(20),
  address_line1 TEXT,
  address_line2 TEXT,
  postal_code VARCHAR(20),
  city   VARCHAR(100),
  country VARCHAR(100),
  date_of_birth DATE,
  profile_picture_url TEXT,
  is_active BOOLEAN DEFAULT TRUE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_auth_users_email  ON auth.users(email);
CREATE INDEX IF NOT EXISTS idx_auth_users_active ON auth.users(is_active);
DROP TRIGGER IF EXISTS trg_auth_users_updated ON auth.users;
CREATE TRIGGER trg_auth_users_updated
BEFORE UPDATE ON auth.users
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- Roles
CREATE TABLE IF NOT EXISTS auth.roles (
  id SERIAL PRIMARY KEY,
  code TEXT NOT NULL UNIQUE,
  label TEXT NOT NULL,
  description TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_auth_roles_code ON auth.roles(code);
DROP TRIGGER IF EXISTS trg_auth_roles_updated ON auth.roles;
CREATE TRIGGER trg_auth_roles_updated
BEFORE UPDATE ON auth.roles
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- Permissions
CREATE TABLE IF NOT EXISTS auth.permissions (
  id SERIAL PRIMARY KEY,
  code TEXT NOT NULL UNIQUE,
  label TEXT NOT NULL,
  description TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
DROP TRIGGER IF EXISTS trg_auth_permissions_updated ON auth.permissions;
CREATE TRIGGER trg_auth_permissions_updated
BEFORE UPDATE ON auth.permissions
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- Junction tables
CREATE TABLE IF NOT EXISTS auth.user_roles (
  user_id INT NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  role_id INT NOT NULL REFERENCES auth.roles(id) ON DELETE CASCADE,
  PRIMARY KEY (user_id, role_id)
);

CREATE TABLE IF NOT EXISTS auth.role_permissions (
  role_id INT NOT NULL REFERENCES auth.roles(id) ON DELETE CASCADE,
  permission_id INT NOT NULL REFERENCES auth.permissions(id) ON DELETE CASCADE,
  PRIMARY KEY (role_id, permission_id)
);

-- Sessions
CREATE TABLE IF NOT EXISTS auth.sessions (
  id SERIAL PRIMARY KEY,
  user_id INT NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  token_hash TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  expires_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_auth_sessions_user_expires ON auth.sessions(user_id, expires_at);


CREATE TABLE IF NOT EXISTS content.categories (
  id   SERIAL PRIMARY KEY,
  code TEXT NOT NULL UNIQUE,
  label TEXT NOT NULL,
  description TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT chk_cat_code_nonvide CHECK (length(btrim(code)) > 0)
);
DROP TRIGGER IF EXISTS trg_cat_upd ON content.categories;
CREATE TRIGGER trg_cat_upd
BEFORE UPDATE ON content.categories
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TABLE IF NOT EXISTS media.assets (
  id              SERIAL PRIMARY KEY,

  kind            TEXT NOT NULL
                  CHECK (kind IN ('image','video','pdf','audio','other')),

  storage_key     TEXT NOT NULL UNIQUE,
  original_name   TEXT,
  mime_type       TEXT NOT NULL,

  file_size       BIGINT
                  CHECK (file_size IS NULL OR file_size >= 0),

  width_px        INT
                  CHECK (width_px IS NULL OR width_px > 0),

  height_px       INT
                  CHECK (height_px IS NULL OR height_px > 0),

  duration_ms     INT
                  CHECK (duration_ms IS NULL OR duration_ms >= 0),

  checksum_md5    TEXT UNIQUE,
  alt_text        TEXT,

  created_by      INT REFERENCES auth.users(id) ON DELETE SET NULL,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE media.assets
DROP CONSTRAINT IF EXISTS assets_created_by_fkey;

ALTER TABLE media.assets
ALTER COLUMN created_by DROP NOT NULL;

UPDATE media.assets
SET created_by = NULL
WHERE created_by IS NOT NULL
  AND created_by NOT IN (
    SELECT id FROM auth.users
  );

ALTER TABLE media.assets
ADD CONSTRAINT assets_created_by_fkey
FOREIGN KEY (created_by)
REFERENCES auth.users(id)
ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS idx_assets_kind
  ON media.assets(kind);

CREATE INDEX IF NOT EXISTS idx_assets_created_at
  ON media.assets(created_at DESC);

CREATE INDEX IF NOT EXISTS idx_assets_created_by
  ON media.assets(created_by);

CREATE TABLE IF NOT EXISTS media.asset_variants (
  id           SERIAL PRIMARY KEY,
  asset_id     INT NOT NULL REFERENCES media.assets(id) ON DELETE CASCADE,
  variant_key  TEXT NOT NULL,
  storage_key  TEXT NOT NULL UNIQUE,
  mime_type    TEXT NOT NULL,
  width_px     INT CHECK (width_px IS NULL OR width_px > 0),
  height_px    INT CHECK (height_px IS NULL OR height_px > 0),
  bitrate_kbps INT CHECK (bitrate_kbps IS NULL OR bitrate_kbps > 0),
  created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (asset_id, variant_key)
);
CREATE INDEX IF NOT EXISTS idx_asset_variants_asset ON media.asset_variants(asset_id);

CREATE TABLE IF NOT EXISTS media.entity_assets (
  id          SERIAL PRIMARY KEY,
  entity_type TEXT NOT NULL CHECK (entity_type IN (
     'category','protocol','protocol_version',
     'checklist','checklist_run',
     'dose_calculation',
     'ue','course','lesson',
     'quiz','quiz_item',
     'favorite','user'
  )),
  entity_id   INT NOT NULL,
  asset_id    INT NOT NULL REFERENCES media.assets(id) ON DELETE CASCADE,
  role        TEXT,
  order_no    INT NOT NULL DEFAULT 0,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (entity_type, entity_id, asset_id)
);
CREATE INDEX IF NOT EXISTS idx_entity_assets_entity ON media.entity_assets(entity_type, entity_id);
CREATE INDEX IF NOT EXISTS idx_entity_assets_asset  ON media.entity_assets(asset_id);

CREATE TABLE IF NOT EXISTS content.protocols (
  id            SERIAL PRIMARY KEY,
  category_id   INT REFERENCES content.categories(id) ON DELETE SET NULL,
  code          TEXT NOT NULL UNIQUE,
  title         TEXT NOT NULL,
  summary       TEXT,
  tags          TEXT[] NOT NULL DEFAULT '{}',
  is_published  BOOLEAN NOT NULL DEFAULT FALSE,
  created_by    INT REFERENCES auth.users(id) ON DELETE SET NULL,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  search_vector TSVECTOR,
  metadata      JSONB NOT NULL DEFAULT '{}'::jsonb,
  external_url  TEXT,
  thumbnail_asset_id INT REFERENCES media.assets(id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_protocols_title_trgm ON content.protocols USING GIN (title gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_protocols_fts        ON content.protocols USING GIN (search_vector);
CREATE INDEX IF NOT EXISTS idx_protocols_published  ON content.protocols (is_published);
CREATE INDEX IF NOT EXISTS idx_protocols_tags_gin   ON content.protocols USING GIN (tags);
CREATE INDEX IF NOT EXISTS idx_protocols_meta_gin   ON content.protocols USING GIN (metadata);

DROP TRIGGER IF EXISTS trg_protocols_upd ON content.protocols;
CREATE TRIGGER trg_protocols_upd
BEFORE UPDATE ON content.protocols
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TABLE IF NOT EXISTS content.protocol_versions (
  id           SERIAL PRIMARY KEY,
  protocol_id  INT NOT NULL REFERENCES content.protocols(id) ON DELETE CASCADE,
  version      INT NOT NULL CHECK (version >= 1),
  body_md      TEXT NOT NULL,
  changelog    TEXT,
  published_at TIMESTAMPTZ,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (protocol_id, version)
);

CREATE OR REPLACE FUNCTION content.fn_update_protocols_search_vector()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
DECLARE
  latest_body TEXT;
  tags_text   TEXT;
BEGIN
  SELECT pv.body_md
  INTO latest_body
  FROM content.protocol_versions pv
  WHERE pv.protocol_id = NEW.id
  ORDER BY COALESCE(pv.published_at, pv.created_at) DESC, pv.version DESC
  LIMIT 1;

  tags_text := array_to_string(NEW.tags, ' ');

  NEW.search_vector :=
      setweight(to_tsvector('simple', unaccent(coalesce(NEW.title,''))),   'A')
    || setweight(to_tsvector('simple', unaccent(coalesce(NEW.summary,''))), 'B')
    || setweight(to_tsvector('simple', unaccent(coalesce(tags_text,''))),   'B')
    || setweight(to_tsvector('simple', unaccent(coalesce(latest_body,''))), 'C');

  RETURN NEW;
END $$;

DROP TRIGGER IF EXISTS trg_protocols_fts ON content.protocols;
CREATE TRIGGER trg_protocols_fts
BEFORE INSERT OR UPDATE ON content.protocols
FOR EACH ROW EXECUTE FUNCTION content.fn_update_protocols_search_vector();

CREATE OR REPLACE FUNCTION content.fn_touch_protocol_on_new_version()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
  UPDATE content.protocols SET updated_at = NOW() WHERE id = NEW.protocol_id;
  RETURN NEW;
END $$;

DROP TRIGGER IF EXISTS trg_touch_protocol ON content.protocol_versions;
CREATE TRIGGER trg_touch_protocol
AFTER INSERT OR UPDATE ON content.protocol_versions
FOR EACH ROW EXECUTE FUNCTION content.fn_touch_protocol_on_new_version();

CREATE TABLE IF NOT EXISTS content.checklists (
    id  SERIAL PRIMARY KEY,
    titre    TEXT NOT NULL,
    description   TEXT,
    items    JSONB NOT NULL,
    is_published  BOOLEAN NOT NULL DEFAULT TRUE,
    created_by INT REFERENCES auth.users(id) ON DELETE SET NULL ,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

DROP TRIGGER IF EXISTS trg_chk_upd ON content.checklists;
CREATE TRIGGER trg_chk_upd BEFORE UPDATE ON content.checklists
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TABLE IF NOT EXISTS content.checklist_runs(
    id   SERIAL PRIMARY KEY,
    checklist_id INT NOT NULL REFERENCES content.checklists(id) ON DELETE CASCADE,
    user_id INT NOT NULL REFERENCES auth.users(id)   ON DELETE CASCADE,
    answers   JSONB NOT NULL,
    signed_by  TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS core.favorites (
    user_id INT NOT NULL REFERENCES auth.users(id)  ON DELETE CASCADE,
    protocol_id INT NOT NULL REFERENCES content.protocols(id) ON DELETE CASCADE,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, protocol_id)
);


CREATE INDEX IF NOT EXISTS idx_fav_user_created ON core.favorites(user_id, created_at DESC);

CREATE TABLE IF NOT EXISTS core.unit_conversions (
  id SERIAL PRIMARY KEY,
  from_unit TEXT NOT NULL,
  to_unit   TEXT NOT NULL,
  factor    NUMERIC NOT NULL, -- multiplier from_unit par factor => to_unit
  UNIQUE(from_unit, to_unit)
); 

CREATE TABLE IF NOT EXISTS core.drugs(
  id     SERIAL PRIMARY KEY,
  name   TEXT NOT NULL UNIQUE,
  act_code   TEXT NULL, 
  default_unit    TEXT NULL,
  metadata JSONB NOT NULL DEFAULT '{}'::json,
  created_at TIMESTAMP NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS core.drug_safety_rules (
  id SERIAL PRIMARY KEY,
  drug_id INT NOT NULL REFERENCES core.drugs(id) ON DELETE CASCADE,
  rule_type TEXT NOT NULL CHECK (rule_type IN ('MAX_PER_KG_PER_DAY','MAX_PER_DOSE','MIN_AGE_Y','MAX_AGE_Y')),
  value NUMERIC NOT NULL,
  unit  TEXT NULL,
  meta JSONB NOT NULL DEFAULT '{}'::jsonb,
  UNIQUE(drug_id, rule_type)
);


CREATE TABLE IF NOT EXISTS core.dose_calculations (
    id        SERIAL PRIMARY KEY,
    user_id   INT REFERENCES auth.users(id) ON DELETE SET NULL,

    context   TEXT NOT NULL DEFAULT 'FREE'
             CHECK (context IN ('FREE','TRAINING_EXERCISE','CLINICAL_CASE')),

    exercise_id INT NULL REFERENCES training.dose_exercises(id) ON DELETE SET NULL,
    case_id     INT NULL REFERENCES training.clinical_cases(id) ON DELETE SET NULL,

    patient_age_y NUMERIC CHECK(patient_age_y IS NULL OR patient_age_y >= 0),
    weight_kg     NUMERIC CHECK(weight_kg IS NULL OR weight_kg > 0),

    drug_name   TEXT NOT NULL,
    dose_input  JSONB NOT NULL,
    dose_result JSONB NOT NULL,

    notes      TEXT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_drug_name_nonvide CHECK (length(btrim(drug_name)) > 0)
);

CREATE INDEX IF NOT EXISTS idx_dose_user_created
  ON core.dose_calculations(user_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_dose_context
  ON core.dose_calculations(context);

DROP TRIGGER IF EXISTS trg_dose_calculations_upd ON core.dose_calculations;
CREATE TRIGGER trg_dose_calculations_upd
BEFORE UPDATE ON core.dose_calculations
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TABLE IF NOT EXISTS core.drug_presentations(
  id                  SERIAL PRIMARY KEY,
  drug_id             INT NOT NULL REFERENCES core.drugs(id) ON DELETE CASCADE,
  label               TEXT NOT NULL,
  concentration_value  NUMERIC NULL,
  concentration_unit   TEXT NULL,
  volume_ml            NUMERIC NULL,
  metadata             JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(drug_id, label)
);

CREATE INDEX IF NOT EXISTS idx_drug_presentations_drug
  ON core.drug_presentations(drug_id);


CREATE TABLE IF NOT EXISTS core.units (
  id SERIAL PRIMARY KEY,
  code TEXT NOT NULL UNIQUE,     -- mg, g, mL, UI, mmol...
  kind TEXT NOT NULL CHECK (kind IN ('mass','volume','dose','time','rate','other')),
  to_base_factor NUMERIC,        -- ex: g -> mg = 1000
  base_code TEXT,                -- mg est la base du 'mass'
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);


-- =================== PROGRAMS / COHORTS / ENROLLMENTS ===================

CREATE TABLE IF NOT EXISTS academics.programs (
  id         SERIAL PRIMARY KEY,
  code       TEXT NOT NULL UNIQUE,
  label      TEXT NOT NULL,
  slug        TEXT UNIQUE,
  ects_total INT,
  description TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS academics.cohorts (
  id         SERIAL PRIMARY KEY,
  program_id INT NOT NULL REFERENCES academics.programs(id) ON DELETE CASCADE,
  label      TEXT NOT NULL,
  year_start INT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (program_id, label)
);

CREATE TABLE IF NOT EXISTS academics.enrollments (
  id           SERIAL PRIMARY KEY,
  cohort_id    INT NOT NULL REFERENCES academics.cohorts(id) ON DELETE CASCADE,
  user_id      INT NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  current_year SMALLINT NOT NULL CHECK (current_year BETWEEN 1 AND 3),
  current_sem  SMALLINT     CHECK (current_sem  BETWEEN 1 AND 6),
  created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (cohort_id, user_id)
);

CREATE INDEX IF NOT EXISTS idx_enroll_user ON academics.enrollments(user_id);

-- =================== YEARS / SEMESTERS / UE ===================

CREATE TABLE IF NOT EXISTS academics.years (
  id         SERIAL PRIMARY KEY,
  program_id INT NOT NULL REFERENCES academics.programs(id) ON DELETE CASCADE,
  year_no    SMALLINT NOT NULL CHECK(year_no BETWEEN 1 AND 3),
  label      TEXT NOT NULL,
  ects       INT,
  UNIQUE(program_id, year_no)
);

CREATE TABLE IF NOT EXISTS academics.semesters (
  id         SERIAL PRIMARY KEY,
  program_id INT NOT NULL REFERENCES academics.programs(id) ON DELETE CASCADE,
  sem_no     SMALLINT NOT NULL CHECK(sem_no BETWEEN 1 AND 6),
  label      TEXT NOT NULL,
  year_no    SMALLINT NOT NULL CHECK(year_no BETWEEN 1 AND 3),
  UNIQUE (program_id, sem_no)
);

CREATE TABLE IF NOT EXISTS academics.ue (
  id           SERIAL PRIMARY KEY,
  program_id   INT NOT NULL REFERENCES academics.programs(id) ON DELETE CASCADE,
  code         TEXT NOT NULL,
  title        TEXT NOT NULL,
  year_no      SMALLINT NOT NULL CHECK (year_no BETWEEN 1 AND 3),
  semester_no  SMALLINT NOT NULL CHECK (semester_no BETWEEN 1 AND 6),
  ects         NUMERIC(4,1) CHECK (ects IS NULL OR ects BETWEEN 0 AND 60),
  order_no     INT NOT NULL DEFAULT 0,
  description  TEXT,
  is_active    BOOLEAN NOT NULL DEFAULT TRUE,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),

  CONSTRAINT uq_academics_ue_program_code UNIQUE (program_id, code)
);

CREATE INDEX IF NOT EXISTS idx_ue_program_year_semester
  ON academics.ue(program_id, year_no, semester_no);
-- =================== COURSES ===================

CREATE TABLE IF NOT EXISTS academics.courses (
  id                    SERIAL PRIMARY KEY,

  ue_id                 INT NOT NULL
                        REFERENCES academics.ue(id)
                        ON DELETE CASCADE,

  code                  TEXT NOT NULL,
  slug                  TEXT UNIQUE,
  title                 TEXT NOT NULL,
  description           TEXT,
  description_short     TEXT,

  semester_no           SMALLINT
                        CHECK (semester_no IS NULL OR semester_no BETWEEN 1 AND 6),

  year_no               SMALLINT
                        CHECK (year_no IS NULL OR year_no BETWEEN 1 AND 3),

  ects                  NUMERIC(4,1),

  order_no              INT NOT NULL DEFAULT 0,

  doc_mode              TEXT NOT NULL DEFAULT 'CLASSIC'
                        CHECK (doc_mode IN ('CLASSIC','SLIDE','SEMI_MANUAL','MANUAL')),

  status                TEXT NOT NULL DEFAULT 'DRAFT'
                        CHECK (status IN ('DRAFT','PUBLISHED','ARCHIVED')),

  is_active             BOOLEAN NOT NULL DEFAULT TRUE,

  cover_asset_id        INT NULL
                        REFERENCES media.assets(id)
                        ON DELETE SET NULL,

  created_by            INT NULL
                        REFERENCES auth.users(id)
                        ON DELETE SET NULL,

  published_version_id  INT NULL,

  created_at            TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at            TIMESTAMPTZ NOT NULL DEFAULT NOW(),

  UNIQUE (ue_id, code)
);

CREATE INDEX IF NOT EXISTS idx_courses_ue
  ON academics.courses(ue_id);

CREATE INDEX IF NOT EXISTS idx_courses_status
  ON academics.courses(status);

CREATE INDEX IF NOT EXISTS idx_courses_active
  ON academics.courses(is_active);

CREATE INDEX IF NOT EXISTS idx_courses_updated_at
  ON academics.courses(updated_at DESC);

CREATE INDEX IF NOT EXISTS idx_courses_order_per_ue
  ON academics.courses(ue_id, order_no);

CREATE INDEX IF NOT EXISTS idx_courses_doc_mode
  ON academics.courses(doc_mode);

CREATE INDEX IF NOT EXISTS idx_courses_cover_asset
  ON academics.courses(cover_asset_id);

CREATE INDEX IF NOT EXISTS idx_courses_title_trgm
  ON academics.courses USING GIN (title gin_trgm_ops);

DROP TRIGGER IF EXISTS trg_courses_touch_updated_at ON academics.courses;
CREATE TRIGGER trg_courses_touch_updated_at
BEFORE UPDATE ON academics.courses
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TABLE IF NOT EXISTS academics.course_tags (
  id          SERIAL PRIMARY KEY,
  label       TEXT NOT NULL UNIQUE,
  slug        TEXT UNIQUE,
  description TEXT,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_course_tags_label_trgm
ON academics.course_tags USING GIN (label gin_trgm_ops);

CREATE TABLE IF NOT EXISTS academics.course_tag_links (
  course_id   INT NOT NULL REFERENCES academics.courses(id) ON DELETE CASCADE,
  tag_id      INT NOT NULL REFERENCES academics.course_tags(id) ON DELETE CASCADE,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  PRIMARY KEY (course_id, tag_id)
);


CREATE INDEX IF NOT EXISTS idx_course_tag_links_tag
ON academics.course_tag_links(tag_id);

CREATE INDEX IF NOT EXISTS idx_course_tag_links_course
ON academics.course_tag_links(course_id);

CREATE TABLE academics.sources (
  id                SERIAL PRIMARY KEY,

  source_type       TEXT NOT NULL DEFAULT 'UPLOAD'
                    CHECK (source_type IN ('UPLOAD','IMPORT','ADMIN','EXTERNAL')),

  title             TEXT NOT NULL,
  original_filename TEXT,
  storage_key       TEXT,
  external_url      TEXT,
  author          TEXT,
  institution     TEXT,
  mime_type         TEXT NOT NULL DEFAULT 'application/pdf',
  file_size         BIGINT CHECK (file_size IS NULL OR file_size >= 0),
  page_count        INT CHECK (page_count IS NULL OR page_count >= 0),
  academic_year   VARCHAR(9); 
  language          TEXT,
  year              INT,

  doc_mode          TEXT NOT NULL DEFAULT 'CLASSIC'
                    CHECK (doc_mode IN ('CLASSIC','SLIDE','SEMI_MANUAL','MANUAL')),

  checksum_md5      TEXT UNIQUE,

  created_by        INT REFERENCES auth.users(id) ON DELETE SET NULL,
  created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_sources_type
  ON academics.sources(source_type);

CREATE INDEX idx_sources_doc_mode
  ON academics.sources(doc_mode);

CREATE INDEX idx_sources_created_at
  ON academics.sources(created_at DESC);

CREATE INDEX idx_sources_title_trgm
  ON academics.sources USING GIN (title gin_trgm_ops);


CREATE TABLE academics.source_files (
  id            SERIAL PRIMARY KEY,
  source_id      INT NOT NULL REFERENCES academics.sources(id) ON DELETE CASCADE,
  pdf_data       BYTEA NOT NULL,
  storage_mode   TEXT NOT NULL DEFAULT 'DB'
                 CHECK (storage_mode IN ('DB')),
  created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (source_id)
);

CREATE INDEX idx_source_files_source_id
  ON academics.source_files(source_id);



CREATE TABLE academics.source_pages (
  id           SERIAL PRIMARY KEY,
  source_id    INT NOT NULL
               REFERENCES academics.sources(id)
               ON DELETE CASCADE,
  page_no      INT NOT NULL
               CHECK (page_no >= 1),
  text         TEXT,
  ocr_text     TEXT,
  word_count   INT, 
  is_title_page BOOLEAN DEFAULT FALSE,
  layout_type TEXT CHECK (layout_type IN ('title_only', 'title_content',
  'content_only', 'image_heavy', 'table', 'quiz',
  'correction',
  'unknown')),
  aspect_ratio  NUMERIC(5,2),
  created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),

  UNIQUE (source_id, page_no)
);


  CREATE INDEX IF NOT EXISTS idx_source_pages_source_page
  ON academics.source_pages(source_id, page_no);

CREATE INDEX IF NOT EXISTS idx_source_pages_layout_type
  ON academics.source_pages(source_id, layout_type);

CREATE INDEX idx_source_pages_text_fts
  ON academics.source_pages
  USING GIN (
    to_tsvector(
      'french',
      COALESCE(text, '') || ' ' || COALESCE(ocr_text, '')
    )
  );

CREATE TABLE academics.page_media_assets (
  id           SERIAL PRIMARY KEY,
  source_id    INT NOT NULL
               REFERENCES academics.sources(id)
               ON DELETE CASCADE,
  page_no      INT NOT NULL
               CHECK (page_no >= 1),
  kind         TEXT NOT NULL
               CHECK (kind IN ('figure','image','manual','embedded')),
  attached_section_id INT REFERENCES academics.sections(id) ON DELETE SET NULL,
  mime_type    TEXT NOT NULL DEFAULT 'image/png',
  attachment_status TEXT DEFAULT 'PENDING'
    CHECK (attachment_status IN (
      'PENDING',    -- pas encore assignée à une section
      'AUTO',       -- assignée automatiquement
      'CONFIRMED',  -- confirmée manuellement
      'EXCLUDED'    -- exclue volontairement
    )),
  storage_key  TEXT,
  data         BYTEA,

  checksum_md5 TEXT NOT NULL,

  bbox         JSONB,
  width_px     INT CHECK (width_px IS NULL OR width_px > 0),
  height_px    INT CHECK (height_px IS NULL OR height_px > 0),

  caption      TEXT,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),

  CONSTRAINT chk_page_media_storage
  CHECK (
    (storage_key IS NOT NULL AND data IS NULL)
    OR
    (storage_key IS NULL AND data IS NOT NULL)
  )
);

CREATE UNIQUE INDEX uq_page_media_assets_source_md5
  ON academics.page_media_assets(source_id, checksum_md5);

CREATE INDEX idx_page_media_assets_source_page
  ON academics.page_media_assets(source_id, page_no);

CREATE INDEX idx_page_media_assets_kind
  ON academics.page_media_assets(kind);


CREATE TABLE academics.course_versions (
  id              SERIAL PRIMARY KEY,

  course_id       INT NOT NULL
                  REFERENCES academics.courses(id)
                  ON DELETE CASCADE,

  version_no      INT NOT NULL CHECK (version_no >= 1),
  version_label   TEXT NOT NULL,

  status          TEXT NOT NULL DEFAULT 'DRAFT'
                  CHECK (status IN ('DRAFT','PUBLISHED','ARCHIVED')),

  changelog       TEXT,
  published_at    TIMESTAMPTZ,

  created_by      INT REFERENCES auth.users(id) ON DELETE SET NULL,

  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

  UNIQUE (course_id, version_no),
  UNIQUE (course_id, version_label)
);

CREATE INDEX idx_course_versions_course
  ON academics.course_versions(course_id);

CREATE INDEX idx_course_versions_status
  ON academics.course_versions(status);

CREATE INDEX idx_course_versions_published_at
  ON academics.course_versions(published_at DESC);

DROP TRIGGER IF EXISTS trg_course_versions_upd ON academics.course_versions;
CREATE TRIGGER trg_course_versions_upd
BEFORE UPDATE ON academics.course_versions
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TABLE academics.course_sources (
  id              SERIAL PRIMARY KEY,

  course_id       INT NOT NULL
                  REFERENCES academics.courses(id)
                  ON DELETE CASCADE,

  version_id      INT NULL
                  REFERENCES academics.course_versions(id)
                  ON DELETE SET NULL,

  source_id       INT NOT NULL
                  REFERENCES academics.sources(id)
                  ON DELETE CASCADE,

  role            TEXT NOT NULL DEFAULT 'PRIMARY'
                  CHECK (role IN ('PRIMARY','SLIDES','HANDOUT','ANNEX','EXAMS','OTHER')),

  doc_mode        TEXT NOT NULL DEFAULT 'CLASSIC'
                  CHECK (doc_mode IN ('CLASSIC','SLIDE','UNKNOWN')),

  images_policy   TEXT NOT NULL DEFAULT 'AUTO'
                  CHECK (images_policy IN ('AUTO','SEMI_MANUAL','PRUDENT')),

  language        TEXT,
  is_primary      BOOLEAN NOT NULL DEFAULT FALSE,

  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

  UNIQUE (course_id, version_id, source_id, role)
);

CREATE INDEX idx_course_sources_course
  ON academics.course_sources(course_id);

CREATE INDEX idx_course_sources_source
  ON academics.course_sources(source_id);

CREATE INDEX idx_course_sources_course_version
  ON academics.course_sources(course_id, version_id);

CREATE UNIQUE INDEX uq_course_sources_one_primary_per_version
  ON academics.course_sources(course_id, version_id)
  WHERE is_primary = TRUE;


CREATE TABLE IF NOT EXISTS academics.detected_headings (
  id SERIAL PRIMARY KEY,
  source_id INT NOT NULL REFERENCES academics.sources(id) ON DELETE CASCADE,
  page_no INT NOT NULL,
  heading_text TEXT NOT NULL,
  heading_level SMALLINT NOT NULL DEFAULT 1,
  confidence NUMERIC(4,2),
  is_validated BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (source_id, page_no, heading_text)
);

CREATE INDEX IF NOT EXISTS idx_detected_headings_source
  ON academics.detected_headings(source_id, page_no);

CREATE INDEX IF NOT EXISTS idx_detected_headings_validated
  ON academics.detected_headings(source_id, is_validated);


ALTER TABLE academics.sections
ADD CONSTRAINT uq_sections_course_version_position
UNIQUE (course_id, version_id, position);




CREATE TABLE academics.sections (
  id                     SERIAL PRIMARY KEY,
  course_id              INT NOT NULL
                         REFERENCES academics.courses(id)
                         ON DELETE CASCADE,
  version_id             INT NOT NULL
                         REFERENCES academics.course_versions(id)
                         ON DELETE CASCADE,
  parent_id              INT
                         REFERENCES academics.sections(id)
                         ON DELETE CASCADE,
  position               INT NOT NULL DEFAULT 0,
  title                  TEXT NOT NULL,
  content_md             TEXT,
  source_page_start      INT,
  source_page_end        INT,
  generation_mode        TEXT DEFAULT 'MANUAL' CHECK (generation_mode IN ('MANUAL', 'AUTO_SLIDE', 'AUTO_CHAPTER','AI')),
  section_type           TEXT NOT NULL DEFAULT 'CONTENT'
                         CHECK (
                           section_type IN (
                             'CONTENT',
                             'INTRO',
                             'CHAPTER',
                             'SUBCHAPTER',
                             'CASE_STUDY',
                             'SUMMARY',
                             'REVISION',
                             'QUIZ'
                           )
                         ),

  pedagogical_objectives TEXT,
  estimated_minutes      INT CHECK (estimated_minutes IS NULL OR estimated_minutes >= 0),
  difficulty             SMALLINT CHECK (difficulty BETWEEN 1 AND 5),

  created_at             TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at             TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_sections_course_ver
  ON academics.sections(course_id, version_id);

CREATE INDEX idx_sections_parent_pos
  ON academics.sections(parent_id, position);

CREATE INDEX idx_sections_type
  ON academics.sections(section_type);

DROP TRIGGER IF EXISTS trg_sections_upd ON academics.sections;
CREATE TRIGGER trg_sections_upd
BEFORE UPDATE ON academics.sections
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TABLE academics.citations (
  id           SERIAL PRIMARY KEY,

  section_id    INT NOT NULL
                REFERENCES academics.sections(id)
                ON DELETE CASCADE,

  source_id     INT NOT NULL
                REFERENCES academics.sources(id)
                ON DELETE CASCADE,

  page_start    INT NOT NULL CHECK (page_start >= 1),
  page_end      INT NOT NULL CHECK (page_end >= page_start),

  quote_text    TEXT,
  citation_note TEXT,

  created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_citations_section
  ON academics.citations(section_id);

CREATE INDEX idx_citations_source_pages
  ON academics.citations(source_id, page_start, page_end);

CREATE TABLE IF NOT EXISTS academics.section_media (
  id            SERIAL PRIMARY KEY,
  section_id    INT NOT NULL REFERENCES academics.sections(id) ON DELETE CASCADE,
  media_asset_id INT NOT NULL REFERENCES academics.page_media_assets(id) ON DELETE CASCADE,
  position      INT NOT NULL DEFAULT 0,
  caption       TEXT,
  alt_text TEXT,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE(section_id, media_asset_id)
);

CREATE INDEX IF NOT EXISTS idx_section_media_section_pos ON academics.section_media(section_id, position);


CREATE TABLE IF NOT EXISTS academics.digitization_jobs (
  id SERIAL PRIMARY KEY,
  source_id INT NOT NULL REFERENCES academics.sources(id) ON DELETE CASCADE,
  course_id INT REFERENCES academics.courses(id) ON DELETE SET NULL,
  status TEXT NOT NULL DEFAULT 'QUEUED',
  step_results JSONB NOT NULL DEFAULT '{}'::jsonb,
  error_message TEXT,
  error_step TEXT,
  started_at TIMESTAMPTZ,
  done_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE academics.digitization_jobs
  ADD COLUMN IF NOT EXISTS error_step TEXT,
  ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW();

DO $$
DECLARE
  constraint_name TEXT;
BEGIN
  FOR constraint_name IN
    SELECT con.conname
    FROM pg_constraint con
    JOIN pg_class rel ON rel.oid = con.conrelid
    JOIN pg_namespace nsp ON nsp.oid = rel.relnamespace
    WHERE nsp.nspname = 'academics'
      AND rel.relname = 'digitization_jobs'
      AND con.contype = 'c'
      AND pg_get_constraintdef(con.oid) ILIKE '%status%'
  LOOP
    EXECUTE format(
      'ALTER TABLE academics.digitization_jobs DROP CONSTRAINT IF EXISTS %I',
      constraint_name
    );
  END LOOP;
END $$;

ALTER TABLE academics.digitization_jobs
  ADD CONSTRAINT ck_digitization_jobs_status
  CHECK (
    status IN (
      'QUEUED',
      'EXTRACTING_TEXT',
      'EXTRACTING_MEDIA',
      'DETECTING_HEADINGS',
      'GENERATING_SECTIONS',
      'ASSIGNING_MEDIA',
      'DONE',
      'ERROR'
    )
  );

CREATE INDEX IF NOT EXISTS idx_digitization_jobs_source
  ON academics.digitization_jobs(source_id);

CREATE INDEX IF NOT EXISTS idx_digitization_jobs_course
  ON academics.digitization_jobs(course_id);

CREATE INDEX IF NOT EXISTS idx_digitization_jobs_status
  ON academics.digitization_jobs(status, created_at DESC);
  

-- =================== ANATOMY  ===================

CREATE TABLE IF NOT EXISTS anatomy.nodes (
  id SERIAL PRIMARY KEY,
  code TEXT UNIQUE,
  title TEXT NOT NULL,
  description_md TEXT,
  node_type TEXT NOT NULL DEFAULT 'STRUCTURE'
    CHECK (node_type IN ('SYSTEM','REGION','STRUCTURE','FUNCTION','CLINICAL')),
  tags TEXT[] NOT NULL DEFAULT '{}',
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_anatomy_nodes_tags
  ON anatomy.nodes USING GIN (tags);

CREATE TABLE IF NOT EXISTS anatomy.edges (
  parent_id INT NOT NULL REFERENCES anatomy.nodes(id) ON DELETE CASCADE,
  child_id  INT NOT NULL REFERENCES anatomy.nodes(id) ON DELETE CASCADE,
  relation  TEXT NOT NULL DEFAULT 'PART_OF'
    CHECK (relation IN ('PART_OF','CONNECTED_TO','SUPPLIES','INNERVATES','DRAINS','RELATED_TO')),
  PRIMARY KEY(parent_id, child_id, relation)
);

CREATE INDEX IF NOT EXISTS idx_anatomy_edges_parent ON anatomy.edges(parent_id);
CREATE INDEX IF NOT EXISTS idx_anatomy_edges_child  ON anatomy.edges(child_id);

CREATE TABLE IF NOT EXISTS academics.course_anatomy (
  id SERIAL PRIMARY KEY,
  course_id INT NOT NULL REFERENCES academics.courses(id) ON DELETE CASCADE,
  node_id   INT NOT NULL REFERENCES anatomy.nodes(id) ON DELETE CASCADE,
  importance INT NOT NULL DEFAULT 3 CHECK (importance BETWEEN 1 AND 5),
  UNIQUE(course_id, node_id)
);


-- =================== LEARNING (types normalisés) ===================
CREATE TABLE IF NOT EXISTS learning.quizzes (
    id              SERIAL PRIMARY KEY,
    titre           TEXT NOT NULL,
    tags            TEXT[] NOT NULL DEFAULT '{}',
    niveau          TEXT,
    is_published    BOOLEAN NOT NULL DEFAULT FALSE,
    mode            TEXT CHECK (mode IN ('entrainement', 'examen_blanc', 'diagnostic')) DEFAULT 'entrainement',
    duration_sec    INT CHECK (duration_sec IS NULL OR duration_sec BETWEEN 30 AND 7200),
    pass_mark       NUMERIC(5, 2),
    shuffle_items   BOOLEAN NOT NULL DEFAULT TRUE,
    shuffle_options BOOLEAN NOT NULL DEFAULT TRUE,
    attempts_limit  INT,
    created_by      INT REFERENCES auth.users(id) ON DELETE SET NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_quizzes_tags ON learning.quizzes USING GIN (tags);
DROP TRIGGER IF EXISTS trg_quizzes_upd ON learning.quizzes;
CREATE TRIGGER trg_quizzes_upd BEFORE UPDATE ON learning.quizzes
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TABLE IF NOT EXISTS learning.quiz_items(
    id   SERIAL PRIMARY KEY,
    quiz_id INT NOT NULL REFERENCES learning.quizzes(id) ON DELETE CASCADE,
    type  TEXT NOT NULL CHECK(type IN('qcm', 'vf', 'carte')),
    question_md  TEXT NOT NULL,
    options_json JSONB,
    bonne_reponse JSONB,
    explication_md TEXT,
    ordre   INT NOT NULL DEFAULT 0,
    difficulty SMALLINT CHECK (difficulty BETWEEN 1 AND 5),
    tags  TEXT[] DEFAULT '{}',
    CONSTRAINT chk_qcm_options CHECK (
            (type <> 'qcm') OR (options_json IS NOT NULL AND jsonb_array_length(options_json) >= 2)
    )
);

CREATE INDEX IF NOT EXISTS idx_quiz_items_quiz ON learning.quiz_items(quiz_id);

CREATE TABLE IF NOT EXISTS learning.quiz_attempts (
  id SERIAL PRIMARY KEY,
  quiz_id INT NOT NULL REFERENCES learning.quizzes(id) ON DELETE CASCADE,
  user_id INT NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  finished_at TIMESTAMPTZ,
  score_raw INT,
  score_max INT,
  meta JSONB NOT NULL DEFAULT '{}'::jsonb
);


CREATE TABLE IF NOT EXISTS learning.quiz_answers(
    id   SERIAL PRIMARY KEY,
    attempt_id INT NOT NULL REFERENCES learning.quiz_attempts(id) ON DELETE CASCADE,
    item_id   INT NOT NULL REFERENCES learning.quiz_items(id) ON DELETE CASCADE,
    answers_json JSONB NOT NULL,
    is_correct BOOLEAN,
    responded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(attempt_id, item_id)
);

CREATE INDEX IF NOT EXISTS idx_answers_attempt ON learning.quiz_answers(attempt_id);

CREATE TABLE IF NOT EXISTS academics.ue_quizzes (
    id  SERIAL PRIMARY KEY,
    ue_id  INT REFERENCES academics.ue(id) ON DELETE CASCADE,
    quiz_id  INT NOT NULL REFERENCES learning.quizzes(id) ON DELETE CASCADE,
    purpose TEXT NOT NULL CHECK(purpose IN ('diagnostic', 'entrainement', 'examen_blanc')),
    weight  NUMERIC(4, 2) NOT NULL DEFAULT 1.0,
    UNIQUE (ue_id, quiz_id, purpose)
);

CREATE INDEX IF NOT EXISTS idx_ue_quizzes_ue ON academics.ue_quizzes(ue_id);

CREATE TABLE IF NOT EXISTS academics.exam_types (
  code        TEXT PRIMARY KEY,
  label       TEXT NOT NULL,
  description TEXT NULL,
  is_active   BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS academics.exam_sessions (
  id            SERIAL PRIMARY KEY,
  course_id     INT NOT NULL
                REFERENCES academics.courses(id)
                ON DELETE CASCADE,

  title         TEXT NOT NULL,
  description   TEXT NULL,

  exam_type     TEXT NOT NULL DEFAULT 'EXAM'
                REFERENCES academics.exam_types(code),

  duration_min  INT NOT NULL CHECK (duration_min > 0),

  max_score     NUMERIC(5,2) NULL,
  pass_score    NUMERIC(5,2) NULL,

  is_active     BOOLEAN NOT NULL DEFAULT TRUE,

  created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at    TIMESTAMPTZ NOT NULL DEFAULT now(),

  UNIQUE(course_id, title)
);

CREATE INDEX IF NOT EXISTS idx_acad_exam_course
  ON academics.exam_sessions(course_id);

CREATE INDEX IF NOT EXISTS idx_acad_exam_type
  ON academics.exam_sessions(exam_type);

CREATE TABLE IF NOT EXISTS academics.exam_parts (
  id       SERIAL PRIMARY KEY,
  exam_id  INT NOT NULL REFERENCES academics.exam_sessions(id) ON DELETE CASCADE,
  quiz_id  INT NOT NULL REFERENCES learning.quizzes(id)       ON DELETE CASCADE,
  order_no INT NOT NULL DEFAULT 0,
  weight   NUMERIC(4,2) NOT NULL DEFAULT 1.0,

  UNIQUE (exam_id, order_no),
  UNIQUE (exam_id, quiz_id)
);

CREATE INDEX IF NOT EXISTS idx_exam_parts_exam
  ON academics.exam_parts(exam_id);


CREATE TABLE IF NOT EXISTS academics.lessons (
  id          SERIAL PRIMARY KEY,
  course_id   INT NOT NULL REFERENCES academics.courses(id) ON DELETE CASCADE,
  version_id  INT NULL REFERENCES academics.course_versions(id) ON DELETE SET NULL,

  lesson_type TEXT NOT NULL
              CHECK (lesson_type IN (
                'INTRO','CHAPTER','REVISION_SHEET','QUIZ','MOCK_EXAM','EXAM','RESOURCE'
              )),

  title       TEXT NOT NULL,
  position    INT  NOT NULL DEFAULT 1,

  content_md  TEXT NULL,

  root_section_id    INT NULL REFERENCES academics.sections(id) ON DELETE SET NULL,
  quiz_id            INT NULL REFERENCES learning.quizzes(id) ON DELETE SET NULL,
  exam_id            INT NULL REFERENCES academics.exam_sessions(id) ON DELETE SET NULL,
  revision_sheet_id INT NULL REFERENCES revision.revision_sheets(id) ON DELETE SET NULL

  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),

  UNIQUE(course_id, version_id, lesson_type, position)
);

CREATE INDEX IF NOT EXISTS idx_lessons_course
  ON academics.lessons(course_id);

CREATE INDEX IF NOT EXISTS idx_lessons_course_version
  ON academics.lessons(course_id, version_id);

CREATE INDEX IF NOT EXISTS idx_lessons_type
  ON academics.lessons(lesson_type);

CREATE TABLE IF NOT EXISTS academics.exam_results (
  id          SERIAL PRIMARY KEY,
  exam_id     INT NOT NULL REFERENCES academics.exam_sessions(id) ON DELETE CASCADE,
  user_id     INT NOT NULL REFERENCES auth.users(id)           ON DELETE CASCADE,

  score_raw   NUMERIC(6,2),
  score_max   NUMERIC(6,2),
  grade       TEXT,

  computed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

  UNIQUE (exam_id, user_id)
);

CREATE INDEX IF NOT EXISTS idx_exam_results_user
  ON academics.exam_results(user_id, exam_id);

CREATE TABLE IF NOT EXISTS revision.entity_links (
  id SERIAL PRIMARY KEY,
  entity_type TEXT NOT NULL CHECK (entity_type IN ('flashcard','revision_sheet')),
  entity_id   INT NOT NULL,
  target_type TEXT NOT NULL CHECK (target_type IN ('course','lesson','ue','section','competency','anatomy_node')),
  target_id   INT NOT NULL,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE(entity_type, entity_id, target_type, target_id)
);

CREATE INDEX IF NOT EXISTS idx_rev_links_target
  ON revision.entity_links(target_type, target_id);

CREATE TABLE IF NOT EXISTS revision.user_favorites (
  user_id  INTEGER NOT NULL,
  sheet_id INTEGER NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  PRIMARY KEY (user_id, sheet_id),
  CONSTRAINT fk_user_fav_sheet
    FOREIGN KEY (sheet_id) REFERENCES revision.revision_sheets(id)
    ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_user_favorites_user_created
ON revision.user_favorites(user_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_user_favorites_sheet
ON revision.user_favorites(sheet_id);

CREATE INDEX IF NOT EXISTS idx_user_favorites_user_sheet
ON revision.user_favorites(user_id, sheet_id);

CREATE INDEX IF NOT EXISTS idx_revision_sheets_target_type_target_id
ON revision.revision_sheets(target_type, target_id);


-- =================== REVISION (types normalisés) ===================
CREATE TABLE IF NOT EXISTS revision.revision_sheets(
  id         SERIAL PRIMARY KEY,
  course_id  INT NULL REFERENCES academics.courses(id) ON DELETE SET NULL,
  version_id INT NULL REFERENCES academics.course_versions(id) ON DELETE SET NULL,
  target_type TEXT NULL
    CHECK (target_type IN ('ue','course','lesson','section','competency','anatomy_node')),
  target_id   INT NULL,
  title      TEXT NOT NULL,
  status     TEXT NOT NULL DEFAULT 'DRAFT'
             CHECK (status IN ('DRAFT','PUBLISHED','ARCHIVED')),
  content_md TEXT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_revision_sheets_target
  ON revision.revision_sheets(target_type, target_id);

CREATE INDEX IF NOT EXISTS idx_revision_sheets_course_compat
  ON revision.revision_sheets(course_id, version_id);

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE conname = 'chk_revision_sheet_has_target'
  ) THEN
    ALTER TABLE revision.revision_sheets
    ADD CONSTRAINT chk_revision_sheet_has_target
    CHECK (
      (target_type IS NOT NULL AND target_id IS NOT NULL)
      OR (course_id IS NOT NULL)
    );
  END IF;
END $$;

-- =========================
-- 2) Sheet Items (texte/sections)
-- =========================
CREATE TABLE IF NOT EXISTS revision.revision_sheet_items (
  id         SERIAL PRIMARY KEY,
  sheet_id   INT NOT NULL REFERENCES revision.revision_sheets(id) ON DELETE CASCADE,

  item_type  TEXT NOT NULL DEFAULT 'BULLET'
             CHECK (item_type IN ('BULLET','DEFINITION','FORMULA','STEP','WARNING','EXAMPLE','QA','HEADING','SECTION')),

  position   INT NOT NULL DEFAULT 1,
  title      TEXT NULL,
  body_md    TEXT NOT NULL,

  source_id  INT NULL REFERENCES academics.sources(id) ON DELETE SET NULL,
  page_start INT NULL,
  page_end   INT NULL,

  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_sheet_items_sheet
  ON revision.revision_sheet_items(sheet_id, position);

CREATE TABLE IF NOT EXISTS revision.sheet_views (
    user_id     INTEGER NOT NULL,
    sheet_id    INTEGER NOT NULL,
    viewed_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, sheet_id),
    CONSTRAINT uq_sheet_views_user_sheet UNIQUE (user_id, sheet_id),
    CONSTRAINT fk_sheet_views_sheet
        FOREIGN KEY (sheet_id)
        REFERENCES revision.revision_sheets(id)
        ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_sheet_views_user_viewed_at
ON revision.sheet_views(user_id, viewed_at DESC);

CREATE INDEX IF NOT EXISTS idx_sheet_views_sheet_id
ON revision.sheet_views(sheet_id);

CREATE TABLE IF NOT EXISTS revision.user_library_preferences (
    user_id           INTEGER PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    default_sort      TEXT NOT NULL DEFAULT 'updated_at',
    default_order     TEXT NOT NULL DEFAULT 'desc',
    default_view_mode TEXT NOT NULL DEFAULT 'list'
        CHECK (default_view_mode IN ('list', 'grouped')),
    last_filters      JSONB NOT NULL DEFAULT '{}'::jsonb,
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_user_library_preferences_updated_at
ON revision.user_library_preferences(updated_at DESC);

CREATE TABLE IF NOT EXISTS revision.saved_library_views (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    name            TEXT NOT NULL,
    scope           TEXT NOT NULL DEFAULT 'all'
        CHECK (scope IN ('all', 'favorites', 'published', 'recent')),
    filters_json    JSONB NOT NULL DEFAULT '{}'::jsonb,
    sort            TEXT NOT NULL DEFAULT 'updated_at',
    order_dir       TEXT NOT NULL DEFAULT 'desc'
        CHECK (order_dir IN ('asc', 'desc')),
    view_mode       TEXT NOT NULL DEFAULT 'list'
        CHECK (view_mode IN ('list', 'grouped')),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_saved_library_view_name UNIQUE (user_id, name)
);

CREATE INDEX IF NOT EXISTS idx_saved_library_views_user_updated
ON revision.saved_library_views(user_id, updated_at DESC);

CREATE TABLE IF NOT EXISTS revision.collections (
    id                          SERIAL PRIMARY KEY,
    user_id                     INTEGER NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    name                        TEXT NOT NULL,
    description                 TEXT,
    collection_type             TEXT NOT NULL DEFAULT 'custom',
    goal                        TEXT,
    session_label               TEXT,
    exam_date                   DATE,
    is_archived                 BOOLEAN NOT NULL DEFAULT FALSE,
    priority                    SMALLINT NOT NULL DEFAULT 3,
    estimated_duration_minutes  INTEGER,
    progress_percent            SMALLINT NOT NULL DEFAULT 0,
    last_studied_at             TIMESTAMPTZ,
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_collections_user_name UNIQUE (user_id, name),
    CONSTRAINT chk_collections_priority CHECK (priority BETWEEN 1 AND 5),
    CONSTRAINT chk_collections_progress_percent CHECK (progress_percent BETWEEN 0 AND 100),
    CONSTRAINT chk_collections_estimated_duration
        CHECK (estimated_duration_minutes IS NULL OR estimated_duration_minutes >= 0)
);

CREATE INDEX IF NOT EXISTS idx_collections_user
ON revision.collections(user_id, updated_at DESC);

CREATE INDEX IF NOT EXISTS idx_collections_user_type
ON revision.collections(user_id, collection_type);

CREATE INDEX IF NOT EXISTS idx_collections_user_archived
ON revision.collections(user_id, is_archived);

CREATE TABLE IF NOT EXISTS revision.collection_items (
    collection_id   INTEGER NOT NULL,
    sheet_id        INTEGER NOT NULL,
    position        INTEGER NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    PRIMARY KEY (collection_id, sheet_id),

    CONSTRAINT fk_collection_items_collection
        FOREIGN KEY (collection_id)
        REFERENCES revision.collections(id)
        ON DELETE CASCADE,

    CONSTRAINT fk_collection_items_sheet
        FOREIGN KEY (sheet_id)
        REFERENCES revision.revision_sheets(id)
        ON DELETE CASCADE
);


CREATE INDEX IF NOT EXISTS idx_collection_items_sheet
ON revision.collection_items(sheet_id);


CREATE INDEX IF NOT EXISTS idx_collection_items_collection_position
ON revision.collection_items(collection_id, position, created_at DESC);

ALTER TABLE revision.collections
DROP CONSTRAINT IF EXISTS chk_collections_priority;

ALTER TABLE revision.collections
ADD CONSTRAINT chk_collections_priority
CHECK (priority BETWEEN 1 AND 5);

ALTER TABLE revision.collections
DROP CONSTRAINT IF EXISTS chk_collections_progress_percent;

ALTER TABLE revision.collections
ADD CONSTRAINT chk_collections_progress_percent
CHECK (progress_percent BETWEEN 0 AND 100);

ALTER TABLE revision.collections
DROP CONSTRAINT IF EXISTS chk_collections_estimated_duration;

ALTER TABLE revision.collections
ADD CONSTRAINT chk_collections_estimated_duration
CHECK (estimated_duration_minutes IS NULL OR estimated_duration_minutes >= 0);


-- =========================
-- 3) Assets (images, etc.) avec position précise
-- =========================
CREATE TABLE IF NOT EXISTS revision.sheet_assets (
  id         SERIAL PRIMARY KEY,
  sheet_id   INT NOT NULL REFERENCES revision.revision_sheets(id) ON DELETE CASCADE,

  asset_type TEXT NOT NULL
    CHECK (asset_type IN ('IMAGE')),

  -- Référence fichier (à adapter à ton système média)
  -- Si tu as déjà une table academics.sources ou media table, on peut référencer:
  source_id  INT NULL REFERENCES academics.sources(id) ON DELETE SET NULL,

  -- Ou stockage direct (si tu gères des URLs)
  file_url   TEXT NULL,

  -- Positionnement
  anchor     TEXT NOT NULL DEFAULT 'PAGE'
    CHECK (anchor IN ('PAGE','ITEM','ABSOLUTE')),

  anchor_item_id INT NULL REFERENCES revision.revision_sheet_items(id) ON DELETE SET NULL,

  page_no    INT NOT NULL DEFAULT 1,
  x          NUMERIC(8,2) NOT NULL DEFAULT 0,   -- unités UI (px) ou mm, à standardiser
  y          NUMERIC(8,2) NOT NULL DEFAULT 0,
  w          NUMERIC(8,2) NOT NULL DEFAULT 100,
  h          NUMERIC(8,2) NOT NULL DEFAULT 100,
  z_index    INT NOT NULL DEFAULT 0,

  caption_md TEXT NULL,

  meta       JSONB NOT NULL DEFAULT '{}'::jsonb,

  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_sheet_assets_sheet
  ON revision.sheet_assets(sheet_id, page_no, z_index);

CREATE INDEX IF NOT EXISTS idx_sheet_assets_anchor_item
  ON revision.sheet_assets(anchor_item_id);

  -- 1) tags sur les fiches
ALTER TABLE revision.revision_sheets
ADD COLUMN IF NOT EXISTS tags TEXT[] NOT NULL DEFAULT '{}';

-- 2) index tags (filtrage rapide)
CREATE INDEX IF NOT EXISTS idx_revision_sheets_tags_gin
ON revision.revision_sheets
USING GIN (tags);

-- 3) full-text search (french) : fiches
CREATE INDEX IF NOT EXISTS idx_revision_sheets_fts_gin
ON revision.revision_sheets
USING GIN (
  to_tsvector('french', COALESCE(title,'') || ' ' || COALESCE(content_md,''))
);

-- 4) full-text search (french) : items
CREATE INDEX IF NOT EXISTS idx_revision_sheet_items_fts_gin
ON revision.revision_sheet_items
USING GIN (
  to_tsvector('french', COALESCE(title,'') || ' ' || COALESCE(body_md,''))
);

-- 5) optionnel mais souvent utile : accélère les jointures/tri
CREATE INDEX IF NOT EXISTS idx_revision_sheet_items_sheet_id
ON revision.revision_sheet_items(sheet_id);

CREATE INDEX IF NOT EXISTS idx_revision_sheets_updated_at
ON revision.revision_sheets(updated_at DESC);

-- =================== LESSONS ===================




CREATE TABLE IF NOT EXISTS academics.lesson_resources (
  id         SERIAL PRIMARY KEY,
  lesson_id  INT  NOT NULL REFERENCES academics.lessons(id) ON DELETE CASCADE,
  type       TEXT NOT NULL CHECK (type IN ('image','video','pdf','link','article','audio','protocol','quiz')),
  title      TEXT,
  url        TEXT,
  protocol_id INT REFERENCES content.protocols(id) ON DELETE SET NULL,
  quiz_id     INT,
  order_no    INT  NOT NULL DEFAULT 0,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_lesson_res ON academics.lesson_resources(lesson_id);


 CREATE TABLE IF NOT EXISTS academics.competencies (
    id   SERIAL PRIMARY KEY,
    code  TEXT NOT NULL UNIQUE,
    label   TEXT NOT NULL,
    description TEXT
 );


CREATE TABLE IF NOT EXISTS academics.ue_competencies (
    id   SERIAL  PRIMARY KEY,
    ue_id  INT NOT NULL REFERENCES academics.ue(id) ON DELETE CASCADE,
    competency_id INT NOT NULL REFERENCES academics.competencies(id) ON DELETE CASCADE,
    UNIQUE(ue_id, competency_id)
);

CREATE TABLE IF NOT EXISTS academics.user_competencies (
    id    SERIAL PRIMARY KEY, 
    user_id  INT NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    competency_id INT NOT NULL REFERENCES academics.competencies(id) ON DELETE CASCADE,
    source TEXT NOT NULL CHECK(source IN ('cours', 'stage','examen')),
    evidence_json JSONB NOT NULL DEFAULT '{}' ::jsonb,
    validated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, competency_id, source)
);

CREATE INDEX IF NOT EXISTS idx_user_comp_user ON academics.user_competencies(user_id);

CREATE TABLE IF NOT EXISTS academics.lesson_progress (
  id SERIAL PRIMARY KEY,
  lesson_id INT NOT NULL REFERENCES academics.lessons(id) ON DELETE CASCADE,
  user_id INT NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  status TEXT NOT NULL CHECK (status IN ('non_commence','en_cours','termine','a_revoir')),
  last_score NUMERIC(5,2),
  attempts INT NOT NULL DEFAULT 0,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (lesson_id, user_id)
);

CREATE INDEX IF NOT EXISTS idx_lesson_prog_user ON academics.lesson_progress(user_id);

CREATE TABLE IF NOT EXISTS academics.prerequisites (
    id   SERIAL PRIMARY KEY,
    ue_id   INT REFERENCES academics.ue(id) ON DELETE CASCADE,
   requires_ue INT NOT NULL REFERENCES academics.ue(id) ON DELETE CASCADE,
  UNIQUE (ue_id, requires_ue),
  CHECK (ue_id <> requires_ue)
);

CREATE TABLE IF NOT EXISTS academics.ue_completion_rules (
    id     SERIAL PRIMARY KEY,
    ue_id   INT NOT NULL REFERENCES academics.ue(id) ON DELETE CASCADE,
    min_avg  NUMERIC(4, 2),
    required_competencies INT[] DEFAULT '{}',
    UNIQUE (ue_id)
);


CREATE OR REPLACE VIEW academics.v_user_ue_progress AS
SELECT
  u.id AS user_id,
  ue.id AS ue_id,
  ue.title AS ue_title,
  COUNT(DISTINCT l.id) AS total_lessons,
  COUNT(DISTINCT lp.id) FILTER (WHERE lp.status IN ('en_cours','termine')) AS started_lessons,
  COUNT(DISTINCT lp.id) FILTER (WHERE lp.status='termine') AS done_lessons
FROM auth.users u
JOIN academics.enrollments e ON e.user_id = u.id
JOIN academics.cohorts co ON co.id = e.cohort_id
JOIN academics.ue ue ON ue.program_id = co.program_id
LEFT JOIN academics.courses c ON c.ue_id = ue.id
LEFT JOIN academics.lessons l ON l.course_id = c.id
LEFT JOIN academics.lesson_progress lp ON lp.lesson_id = l.id AND lp.user_id = u.id
GROUP BY u.id, ue.id, ue.title;

-- =================== TRAINING (types normalisés) ===================
CREATE TABLE IF NOT EXISTS training.dose_exercises (
  id           SERIAL PRIMARY KEY,
  title        TEXT NOT NULL,
  statement_md TEXT NOT NULL,

  exercise_type TEXT NOT NULL DEFAULT 'DOSE_BASIC'
    CHECK (exercise_type IN (
      'DOSE_BASIC',        -- ex mg/kg
      'DILUTION',          -- reconstitution / dilution
      'INFUSION_RATE',     -- débit ml/h, gouttes/min
      'CONCENTRATION',     -- mg/ml, UI/ml, etc.
      'PEDIATRIC',         -- pédiatrie (poids + sécurité)
      'UNIT_CONVERSION',   -- conversions
      'MIXED'              -- combo
    )),

  difficulty   INT NOT NULL DEFAULT 1 CHECK (difficulty BETWEEN 1 AND 10),
  tags         TEXT[] NOT NULL DEFAULT '{}',

  expected     JSONB NOT NULL DEFAULT '{}'::jsonb,
  solution_steps JSONB NOT NULL DEFAULT '[]'::jsonb,

  created_by   INT REFERENCES auth.users(id) ON DELETE SET NULL,
  source       TEXT NOT NULL DEFAULT 'TEACHER'
              CHECK (source IN ('TEACHER','AI','IMPORT')),

  metadata     JSONB NOT NULL DEFAULT '{}'::jsonb,

  created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_dose_exercises_difficulty
  ON training.dose_exercises(difficulty);

CREATE INDEX IF NOT EXISTS idx_dose_exercises_type
  ON training.dose_exercises(exercise_type);

CREATE INDEX IF NOT EXISTS idx_dose_exercises_tags
  ON training.dose_exercises USING GIN (tags);

CREATE TABLE training.dose_attempts (
  id            SERIAL PRIMARY KEY,
  user_id       INT NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  exercise_id   INT NOT NULL REFERENCES training.dose_exercises(id) ON DELETE CASCADE,

  submitted_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  submitted_value NUMERIC NULL,
  submitted_unit  TEXT NULL,

  is_correct    BOOLEAN NOT NULL DEFAULT FALSE,
  score         NUMERIC(5,2) NOT NULL DEFAULT 0,
  error_codes   TEXT[] NOT NULL DEFAULT '{}'::text[],

  ai_feedback_md TEXT NULL,

  calculation_id INT NULL REFERENCES core.dose_calculations(id) ON DELETE SET NULL,

  time_ms      INT NULL,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_dose_attempts_user_time
  ON training.dose_attempts(user_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_dose_attempts_exercise
  ON training.dose_attempts(exercise_id);

CREATE TABLE IF NOT EXISTS training.clinical_cases (
  id          SERIAL PRIMARY KEY,
  title       TEXT NOT NULL,
  intro_md    TEXT NOT NULL,

  difficulty  INT NOT NULL DEFAULT 1 CHECK (difficulty BETWEEN 1 AND 10),
  tags        TEXT[] NULL,

  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS training.case_steps (
  id        SERIAL PRIMARY KEY,
  case_id   INT NOT NULL REFERENCES training.clinical_cases(id) ON DELETE CASCADE,
  position  INT NOT NULL DEFAULT 1,

  prompt_md TEXT NOT NULL,

  step_type TEXT NOT NULL DEFAULT 'MCQ'
            CHECK (step_type IN ('MCQ','FREE','CALC','DECISION')),

  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),

  UNIQUE(case_id, position)
);

CREATE INDEX IF NOT EXISTS idx_case_steps_case_pos
  ON training.case_steps(case_id, position);

CREATE TABLE IF NOT EXISTS training.case_step_choices (
  id        SERIAL PRIMARY KEY,
  step_id   INT NOT NULL REFERENCES training.case_steps(id) ON DELETE CASCADE,
  position  INT NOT NULL DEFAULT 1,

  label     TEXT NOT NULL,
  is_correct BOOLEAN NOT NULL DEFAULT FALSE,
  feedback_md TEXT NULL,

  UNIQUE(step_id, position)
);
CREATE TABLE IF NOT EXISTS training.case_attempts (
  id        SERIAL PRIMARY KEY,
  user_id   INT NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  case_id   INT NOT NULL REFERENCES training.clinical_cases(id) ON DELETE CASCADE,

  score     NUMERIC NOT NULL DEFAULT 0,
  completed BOOLEAN NOT NULL DEFAULT FALSE,

  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS training.case_step_answers (
  id          SERIAL PRIMARY KEY,
  attempt_id  INT NOT NULL REFERENCES training.case_attempts(id) ON DELETE CASCADE,
  step_id     INT NOT NULL REFERENCES training.case_steps(id) ON DELETE CASCADE,

  selected_choice_id INT NULL REFERENCES training.case_step_choices(id) ON DELETE SET NULL,
  free_answer_text   TEXT NULL,

  is_correct BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),

  UNIQUE(attempt_id, step_id)
);

CREATE TABLE IF NOT EXISTS training.level_tiers (
  id        SERIAL PRIMARY KEY,
  level     INT NOT NULL,
  tier      INT NOT NULL,
  xp_min    INT NOT NULL,
  xp_max    INT NOT NULL,

  unlock_rule JSONB NULL,

  UNIQUE(level, tier),
  UNIQUE(xp_min, xp_max)
);

CREATE TABLE IF NOT EXISTS training.dose_exercise_competencies (
  id            SERIAL PRIMARY KEY,
  exercise_id   INT NOT NULL REFERENCES training.dose_exercises(id) ON DELETE CASCADE,
  competency_id INT NOT NULL REFERENCES academics.competencies(id) ON DELETE CASCADE,
  weight        NUMERIC(4,2) NOT NULL DEFAULT 1.0,
  UNIQUE(exercise_id, competency_id)
);

CREATE INDEX IF NOT EXISTS idx_dose_ex_comp_ex
  ON training.dose_exercise_competencies(exercise_id);


CREATE TABLE training.dose_attempt_feedback (
  id          SERIAL PRIMARY KEY,
  attempt_id  INT NOT NULL REFERENCES training.dose_attempts(id) ON DELETE CASCADE,
  code        TEXT NOT NULL,
  severity    INT NOT NULL DEFAULT 1 CHECK (severity BETWEEN 1 AND 5),
  message_md  TEXT NOT NULL,
  meta        JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_dose_feedback_attempt
  ON training.dose_attempt_feedback(attempt_id);

-- =================== COMMUNICATION    ===================

CREATE TABLE IF NOT EXISTS comms.threads (
    id   SERIAL PRIMARY KEY,
    thread_type TEXT NOT NULL CHECK(thread_type IN ('direct', 'group', 'cohort','course','lesson','support')),
    title TEXT,
    created_by INT REFERENCES auth.users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_activity TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


CREATE TABLE IF NOT EXISTS comms.thread_participants (
    thread_id INT NOT NULL REFERENCES comms.threads(id) ON DELETE CASCADE ,
    user_id INT NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    role  TEXT CHECK (role IN ('owner', 'menber', 'moderator')),
    joined_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (thread_id, user_id)
);

CREATE INDEX IF NOT EXISTS idx_threads_type_last
  ON comms.threads(thread_type, last_activity DESC);

CREATE INDEX IF NOT EXISTS idx_thread_participants_user
  ON comms.thread_participants(user_id);

CREATE TABLE IF NOT EXISTS comms.messages_shadow (
  id           SERIAL PRIMARY KEY,
  thread_id    INT NOT NULL REFERENCES comms.threads(id) ON DELETE CASCADE,
  user_id      INT REFERENCES auth.users(id) ON DELETE SET NULL,
  mongo_msg_id TEXT NOT NULL,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  edited_at    TIMESTAMPTZ,
  deleted_at   TIMESTAMPTZ,
  UNIQUE (thread_id, mongo_msg_id)
);
CREATE INDEX IF NOT EXISTS idx_msgshadow_thread_created ON comms.messages_shadow(thread_id, created_at);
CREATE INDEX IF NOT EXISTS idx_msgshadow_user_created   ON comms.messages_shadow(user_id, created_at);

CREATE TABLE IF NOT EXISTS comms.message_attachments (
  id         SERIAL PRIMARY KEY,
  message_id INT NOT NULL REFERENCES comms.messages_shadow(id) ON DELETE CASCADE,
  asset_id   INT NOT NULL REFERENCES media.assets(id)          ON DELETE CASCADE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (message_id, asset_id)
);

CREATE TABLE IF NOT EXISTS comms.calls (
  id           SERIAL PRIMARY KEY,
  thread_id    INT REFERENCES comms.threads(id) ON DELETE SET NULL,
  created_by   INT REFERENCES auth.users(id)  ON DELETE SET NULL,
  status       TEXT NOT NULL CHECK (status IN ('scheduled','ringing','live','ended','canceled')) DEFAULT 'scheduled',
  scheduled_at TIMESTAMPTZ,
  started_at   TIMESTAMPTZ,
  ended_at     TIMESTAMPTZ,
  signaling    JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_calls_status_time ON comms.calls(status, COALESCE(started_at, scheduled_at));
CREATE INDEX IF NOT EXISTS idx_calls_thread      ON comms.calls(thread_id);

CREATE TABLE IF NOT EXISTS comms.call_participants (
  call_id   INT NOT NULL REFERENCES comms.calls(id) ON DELETE CASCADE,
  user_id   INT NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  role TEXT CHECK (role IN ('owner','member','moderator')),
  joined_at TIMESTAMPTZ,
  left_at   TIMESTAMPTZ,
  PRIMARY KEY (call_id, user_id)
);

CREATE TABLE IF NOT EXISTS comms.message_reactions (
  message_id INT NOT NULL REFERENCES comms.messages_shadow(id) ON DELETE CASCADE,
  user_id    INT NOT NULL REFERENCES auth.users(id)          ON DELETE CASCADE,
  emoji      TEXT NOT NULL,
  reacted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  PRIMARY KEY (message_id, user_id, emoji)
);

CREATE TABLE IF NOT EXISTS news.feeds (
    id    SERIAL   PRIMARY KEY,
    name    TEXT NOT NULL,
    url TEXT NOT NULL UNIQUE,
    category TEXT,
    country  TEXT,
    language TEXT,
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS news.articles (
    id      SERIAL PRIMARY KEY,
    feed_id INT REFERENCES news.feeds(id) ON DELETE SET NULL,
    title  TEXT NOT  NULL ,
    url TEXT  NOT NULL UNIQUE,
    published_at TIMESTAMPTZ,
    authors TEXT[],
    experct TEXT,
    content_md TEXT,
    topics TEXT[] NOT NULL DEFAULT '{}',
    importance SMALLINT CHECK (importance BETWEEN 1 AND 5),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS news.user_bookmarks (
  id SERIAL PRIMARY KEY,
  user_id INT NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  article_id INT NOT NULL REFERENCES news.articles(id) ON DELETE CASCADE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (user_id, article_id)
);


CREATE TABLE IF NOT EXISTS ai.documents( 
    id     SERIAL PRIMARY KEY,
    owner_id INT REFERENCES auth.users(id) ON DELETE SET NULL,
    origin   TEXT NOT NULL CHECK (origin IN ('upload', 'url', 'official', 'note')),
    title  TEXT,
    url  TEXT,
    file_key TEXT,
    language TEXT,
    raw_md  TEXT,
    meta  JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


CREATE TABLE IF NOT EXISTS ai.document_chunks (
    id     SERIAL PRIMARY KEY,
    doc_id   INT NOT NULL REFERENCES ai.documents(id) ON DELETE CASCADE,
    seq   INT NOT NULL,
    content_md TEXT NOT NULL,
    UNIQUE (doc_id, seq)
);

CREATE TABLE IF NOT EXISTS ai.extractions (
    id    SERIAL PRIMARY KEY,
    doc_id   INT NOT NULL REFERENCES ai.documents(id) ON DELETE CASCADE,
    schema_code TEXT NOT NULL,
    data_json JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ai.generated_notes (
   id   SERIAL PRIMARY KEY,
   doc_id INT REFERENCES ai.documents(id) ON DELETE SET NULL,
   ue_id  INT REFERENCES academics.ue(id) ON DELETE SET NULL, 
   lesson_id INT REFERENCES academics.lessons(id) ON DELETE SET NULL,
   title TEXT NOT NULL,
   content_md  TEXT NOT NULL,
   citations JSONB NOT NULL DEFAULT '[]'::jsonb,
   created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ai.generated_quizzes (
  id           SERIAL PRIMARY KEY,
  source       TEXT NOT NULL CHECK (source IN ('document','lesson','ue','article')),
  source_id    INT,
  quiz_id      INT NOT NULL REFERENCES learning.quizzes(id) ON DELETE CASCADE,
  method       TEXT,
  quality_score NUMERIC(4,2),
  created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ai.verified_sources (
  id          SERIAL PRIMARY KEY,
  title       TEXT NOT NULL,
  url         TEXT NOT NULL UNIQUE,
  publisher   TEXT,
  source_type TEXT,
  last_checked TIMESTAMPTZ,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ai.content_citations (
  id          SERIAL PRIMARY KEY,
  entity_type TEXT NOT NULL CHECK (entity_type IN ('ue','course','lesson','protocol','note')),
  entity_id   INT NOT NULL,
  source_id   INT NOT NULL REFERENCES ai.verified_sources(id) ON DELETE CASCADE,
  note        TEXT,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (entity_type, entity_id, source_id)
);

CREATE TABLE IF NOT EXISTS ai.jobs (
  id        SERIAL PRIMARY KEY,
  kind      TEXT NOT NULL CHECK (kind IN ('ingest','chunk','embed','extract','generate_note','generate_quiz','image_fetch')),
  payload   JSONB NOT NULL,
  status    TEXT NOT NULL CHECK (status IN ('queued','running','done','error')) DEFAULT 'queued',
  error     TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ai_jobs_status ON ai.jobs(status);


CREATE TABLE IF NOT EXISTS ai.tutor_messages (
  id SERIAL PRIMARY KEY,
  user_id INT REFERENCES auth.users(id) ON DELETE SET NULL,
  context TEXT NOT NULL CHECK (context IN ('DOSE_TRAINING','DOSE_FREE','COURSE_HELP')),
  ref_id INT NULL, -- attempt_id ou calculation_id
  role TEXT NOT NULL CHECK (role IN ('user','assistant','system')),
  content_md TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS revision.notes (
  id            SERIAL PRIMARY KEY,
  owner_id      INT REFERENCES auth.users(id) ON DELETE SET NULL,
  ue_id         INT REFERENCES academics.ue(id) ON DELETE SET NULL,
  lesson_id     INT REFERENCES academics.lessons(id) ON DELETE SET NULL,
  title         TEXT NOT NULL,
  content_md    TEXT NOT NULL,
  is_ai_generated BOOLEAN NOT NULL DEFAULT FALSE,
  sources       JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
DROP TRIGGER IF EXISTS trg_rev_notes_upd ON revision.notes;
CREATE TRIGGER trg_rev_notes_upd BEFORE UPDATE ON revision.notes
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TABLE revision.flashcards (
  id             SERIAL PRIMARY KEY,
  note_id         INT NULL,
  lesson_id        INT NULL,
  front_md        TEXT NOT NULL,
  back_md         TEXT NOT NULL,
  tags            TEXT[] NOT NULL DEFAULT '{}',
  source_type     TEXT NULL,          
  source_id       INT NULL,          
  source_item_id  INT NULL,           

  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_flashcards_lesson
  ON revision.flashcards(lesson_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_flashcards_note
  ON revision.flashcards(note_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_flashcards_source
  ON revision.flashcards(source_type, source_id, source_item_id);

CREATE UNIQUE INDEX uq_flashcards_generated_source
ON revision.flashcards(source_type, source_id, source_item_id)
WHERE source_type IS NOT NULL AND source_id IS NOT NULL AND source_item_id IS NOT NULL;

CREATE TABLE IF NOT EXISTS revision.srs_schedules (
  id           SERIAL PRIMARY KEY,
  user_id      INT NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  flashcard_id INT NOT NULL REFERENCES revision.flashcards(id) ON DELETE CASCADE,
  interval_days INT NOT NULL DEFAULT 1,
  ease_factor  NUMERIC(4,2) NOT NULL DEFAULT 2.5,
  repetitions  INT NOT NULL DEFAULT 0,
  due_at       TIMESTAMPTZ NOT NULL,
  updated_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (user_id, flashcard_id)
);

CREATE TABLE IF NOT EXISTS revision.srs_reviews (
  id           SERIAL PRIMARY KEY,
  user_id      INT NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  flashcard_id INT NOT NULL REFERENCES revision.flashcards(id) ON DELETE CASCADE,
  quality      SMALLINT NOT NULL CHECK (quality BETWEEN 0 AND 5),
  reviewed_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  meta         JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_srs_schedules_user_due
ON revision.srs_schedules(user_id, due_at);

CREATE INDEX IF NOT EXISTS idx_srs_reviews_user_reviewed
ON revision.srs_reviews(user_id, reviewed_at DESC);

CREATE INDEX IF NOT EXISTS idx_srs_reviews_user_reviewed_at
  ON revision.srs_reviews(user_id, reviewed_at DESC);

CREATE INDEX IF NOT EXISTS idx_srs_schedules_user_due_at
  ON revision.srs_schedules(user_id, due_at);

CREATE INDEX IF NOT EXISTS idx_events_user_created_at
  ON analytics.events(user_id, created_at DESC);

CREATE TABLE IF NOT EXISTS revision.gamification_users (
  user_id INT PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  points INT NOT NULL DEFAULT 0,
  level INT NOT NULL DEFAULT 1,
  last_review_date DATE NULL,
  streak_days INT NOT NULL DEFAULT 0,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_gamification_users_points
  ON revision.gamification_users(points DESC);

CREATE INDEX IF NOT EXISTS idx_gamification_users_streak
ON revision.gamification_users(streak_days DESC);

CREATE TABLE IF NOT EXISTS revision.badges (
  id          SERIAL PRIMARY KEY,
  code        TEXT NOT NULL UNIQUE,
  label       TEXT NOT NULL,
  description TEXT,
  icon        TEXT
);

CREATE TABLE IF NOT EXISTS revision.user_badges (
  id        SERIAL PRIMARY KEY,
  user_id INT NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  badge_id  INT NOT NULL REFERENCES revision.badges(id) ON DELETE CASCADE,
  earned_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (user_id, badge_id)
);

CREATE INDEX IF NOT EXISTS idx_user_badges_user
  ON revision.user_badges(user_id, earned_at DESC);


CREATE TABLE IF NOT EXISTS revision.srs_sessions (
  id            UUID PRIMARY KEY,
  user_id INT NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  status        TEXT NOT NULL DEFAULT 'ACTIVE', 
  created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  completed_at  TIMESTAMPTZ NULL,
  meta          JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_srs_sessions_user_created
  ON revision.srs_sessions(user_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_srs_sessions_user_status
ON revision.srs_sessions(user_id, status, created_at DESC);

CREATE TABLE IF NOT EXISTS revision.srs_session_items (
  session_id   UUID NOT NULL REFERENCES revision.srs_sessions(id) ON DELETE CASCADE,
  position     INT NOT NULL,
  flashcard_id INT NOT NULL REFERENCES revision.flashcards(id) ON DELETE CASCADE,
  revealed_at  TIMESTAMPTZ NULL,
  reviewed_at  TIMESTAMPTZ NULL,
  review_id    INT NULL REFERENCES revision.srs_reviews(id) ON DELETE SET NULL,
  PRIMARY KEY (session_id, position),
  UNIQUE (session_id, flashcard_id)
);

CREATE INDEX IF NOT EXISTS idx_srs_session_items_session_pos
  ON revision.srs_session_items(session_id, position);

CREATE INDEX IF NOT EXISTS idx_srs_session_items_session_fid
  ON revision.srs_session_items(session_id, flashcard_id);

CREATE TABLE IF NOT EXISTS analytics.events (
  id          SERIAL PRIMARY KEY,
  user_id     INT REFERENCES auth.users(id) ON DELETE SET NULL,
  event_name  TEXT NOT NULL,
  event_props JSONB NOT NULL DEFAULT '{}'::jsonb,
  context     JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT chk_event_name_nonvide CHECK (length(btrim(event_name)) > 0)
);
CREATE INDEX IF NOT EXISTS idx_events_user_created ON analytics.events(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_events_name_created ON analytics.events(event_name, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_events_created      ON analytics.events(created_at DESC);

CREATE INDEX IF NOT EXISTS idx_analytics_events_sheet_event
ON analytics.events (
    user_id,
    event_name,
    ((event_props->>'sheet_id')::int),
    created_at DESC
);

CREATE INDEX IF NOT EXISTS idx_analytics_events_sheet_published
ON analytics.events (
    user_id,
    ((event_props->>'sheet_id')::int),
    created_at DESC
)
WHERE event_name = 'sheet_published';


INSERT INTO content.categories (code, label) VALUES
 ('urgence','Urgences'), ('pediatrie','Pédiatrie'), ('geriatrie','Gériatrie')
ON CONFLICT (code) DO NOTHING;

DO $$
DECLARE v_uid INT; v_cat INT; v_pid INT; v_asset INT;
BEGIN
  SELECT id INTO v_uid FROM auth.users WHERE email='admin@admin.com';
  SELECT id INTO v_cat FROM content.categories WHERE code='urgence';

  INSERT INTO content.protocols (category_id, code, title, summary, tags, is_published, created_by)
  VALUES (v_cat,'abc-surveillance','Surveillance ABC',
          'Airway, Breathing, Circulation', ARRAY['abc','urgence'], TRUE, v_uid)
  ON CONFLICT (code) DO NOTHING;

  SELECT id INTO v_pid FROM content.protocols WHERE code='abc-surveillance';

  IF v_pid IS NOT NULL THEN
    INSERT INTO content.protocol_versions (protocol_id, version, body_md, changelog, published_at)
    VALUES (v_pid,1,'# ABC
- A : voies aériennes
- B : ventilation
- C : circulation
','Initiale', NOW())
    ON CONFLICT DO NOTHING;
    UPDATE content.protocols SET updated_at = NOW() WHERE id = v_pid;

    INSERT INTO media.assets(kind, storage_key, mime_type, width_px, height_px, alt_text, created_by)
    VALUES ('image','/cdn/protocols/abc/cover.jpg','image/jpeg',1200,800,'Schéma ABC',v_uid)
    ON CONFLICT (storage_key) DO NOTHING;

    SELECT id INTO v_asset FROM media.assets WHERE storage_key='/cdn/protocols/abc/cover.jpg';
    IF v_asset IS NOT NULL THEN
      INSERT INTO media.entity_assets(entity_type, entity_id, asset_id, role, order_no)
      VALUES ('protocol', v_pid, v_asset, 'cover', 0)
      ON CONFLICT DO NOTHING;
    END IF;
  END IF;
END $$;

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1
    FROM pg_constraint
    WHERE conname = 'fk_courses_published_version'
  ) THEN
    ALTER TABLE academics.courses
    ADD CONSTRAINT fk_courses_published_version
    FOREIGN KEY (published_version_id)
    REFERENCES academics.course_versions(id)
    ON DELETE SET NULL;
  END IF;
END $$;

ALTER TABLE academics.source_files
ADD CONSTRAINT uq_source_files_source_id UNIQUE (source_id);

UPDATE media.assets
SET storage_key = regexp_replace(storage_key, '^/+', '')
WHERE storage_key LIKE '/covers/%';

ALTER TABLE academics.page_media_assets
  ADD COLUMN IF NOT EXISTS attached_section_id INT
    REFERENCES academics.sections(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS attachment_status TEXT NOT NULL DEFAULT 'PENDING';

DO $$
DECLARE
  constraint_name TEXT;
BEGIN
  FOR constraint_name IN
    SELECT con.conname
    FROM pg_constraint con
    JOIN pg_class rel ON rel.oid = con.conrelid
    JOIN pg_namespace nsp ON nsp.oid = rel.relnamespace
    WHERE nsp.nspname = 'academics'
      AND rel.relname = 'page_media_assets'
      AND con.contype = 'c'
      AND pg_get_constraintdef(con.oid) ILIKE '%attachment_status%'
  LOOP
    EXECUTE format(
      'ALTER TABLE academics.page_media_assets DROP CONSTRAINT IF EXISTS %I',
      constraint_name
    );
  END LOOP;
END $$;

ALTER TABLE academics.page_media_assets
  ADD CONSTRAINT ck_page_media_assets_attachment_status
  CHECK (attachment_status IN ('PENDING', 'AUTO', 'CONFIRMED', 'EXCLUDED'));

CREATE INDEX IF NOT EXISTS idx_page_media_assets_section
  ON academics.page_media_assets(attached_section_id);

CREATE INDEX IF NOT EXISTS idx_page_media_assets_status
  ON academics.page_media_assets(source_id, attachment_status);
