-- Reference schema for self-hosting Bible translations (LEB, and optionally
-- CSB/NIV/NKJV mirrored from API.Bible) in Supabase/Postgres, matching what
-- load_to_supabase.py expects. Adjust to fit your existing Bible Lab schema
-- if you already have tables with different names/columns -- the important
-- thing is that each verse ties to a translation_id and carries the fields
-- needed to render attribution correctly per translation.

create table if not exists translations (
    id            text primary key,          -- 'LEB', 'CSB', 'NIV', 'NKJV', ...
    name          text not null,
    abbreviation  text not null,
    language      text not null default 'eng',
    copyright     text not null,              -- attribution string, see docs/ATTRIBUTION.md
    license_url   text,
    source        text not null default 'self-hosted'  -- 'self-hosted' | 'api.bible'
);

create table if not exists verses (
    id             text not null,             -- 'GEN.1.1'
    translation_id text not null references translations(id) on delete cascade,
    book_id        text not null,             -- USFM 3-letter code, e.g. 'GEN'
    chapter        integer not null,
    verse          integer not null,
    reference      text not null,             -- 'Genesis 1:1'
    content        text not null,
    heading        text,
    footnotes      jsonb default '[]'::jsonb,
    primary key (translation_id, id)
);

create index if not exists idx_verses_translation_book_chapter
    on verses (translation_id, book_id, chapter);

-- Full-text search index (Postgres native), scoped per translation so
-- searching "LEB only" or "all translations" both work efficiently.
create index if not exists idx_verses_content_fts
    on verses using gin (to_tsvector('english', content));

-- Example query: full-text search within a single translation
-- select reference, content
-- from verses
-- where translation_id = 'LEB'
--   and to_tsvector('english', content) @@ plainto_tsquery('english', 'good shepherd')
-- limit 20;

-- Example query: parallel view across translations for one verse
-- select v.translation_id, v.reference, v.content, t.copyright
-- from verses v join translations t on t.id = v.translation_id
-- where v.id = 'JHN.3.16'
-- order by v.translation_id;
