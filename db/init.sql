CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. Anonymous User Profiles (Replaces Auth for MVP)
CREATE TABLE IF NOT EXISTS user_profiles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    track VARCHAR(16) NOT NULL CHECK (track IN ('ic', 'leader')),
    focus_topics TEXT[] NOT NULL,
    depth_level SMALLINT NOT NULL DEFAULT 2 CHECK (depth_level BETWEEN 1 AND 3),
    topic_depths JSONB NOT NULL DEFAULT '{}'::jsonb,
    preference_embedding VECTOR(768),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 2. Posts (Carousel Parent)
CREATE TABLE IF NOT EXISTS posts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source_url TEXT NOT NULL,
    source_url_hash VARCHAR(64) NOT NULL,
    source_title TEXT NOT NULL,
    track VARCHAR(16) NOT NULL CHECK (track IN ('ic', 'leader')),
    topic VARCHAR(64) NOT NULL,
    depth_level SMALLINT NOT NULL CHECK (depth_level BETWEEN 1 AND 3),
    title VARCHAR(180) NOT NULL,
    caption TEXT NOT NULL,
    tags TEXT[] DEFAULT '{}',
    slide_count SMALLINT NOT NULL,
    embedding VECTOR(768) NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    status VARCHAR(16) NOT NULL DEFAULT 'published' CHECK (status IN ('draft', 'published', 'archived')),
    published_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (source_url_hash, track)
);

CREATE INDEX IF NOT EXISTS idx_posts_embedding ON posts USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS idx_posts_track_topic ON posts (track, topic, depth_level, published_at DESC);

-- 3. Post Slides (Ordered PNGs in Cloudflare R2 or local media volume)
CREATE TABLE IF NOT EXISTS post_slides (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    post_id UUID NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    slide_number SMALLINT NOT NULL,
    image_url TEXT NOT NULL,
    alt_text TEXT NOT NULL,
    UNIQUE (post_id, slide_number)
);

-- 4. Append-Only Interaction Event Log
CREATE TABLE IF NOT EXISTS interactions (
    id BIGSERIAL PRIMARY KEY,
    profile_id UUID NOT NULL REFERENCES user_profiles(id) ON DELETE CASCADE,
    post_id UUID NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    event_type VARCHAR(32) NOT NULL CHECK (
        event_type IN (
            'impression',
            'dwell',
            'swipe_complete',
            'save',
            'unsave',
            'click_source',
            'depth_too_basic',
            'depth_just_right',
            'depth_too_deep',
            'pulse_check_correct',
            'pulse_check_wrong'
        )
    ),
    value_numeric REAL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_interactions_profile_post ON interactions (profile_id, post_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_interactions_event_created ON interactions (event_type, created_at DESC);

-- 5. Runtime Application Settings (e.g., active LLM provider, models, optional UI overrides)
CREATE TABLE IF NOT EXISTS app_settings (
    key VARCHAR(64) PRIMARY KEY,
    value JSONB NOT NULL DEFAULT '{}'::jsonb,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
