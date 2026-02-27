"""
SQL migration script for initial database schema

Run with: psql -U postgres -d pasokwatch -f migrations/001_initial_schema.sql
Or via Alembic: alembic upgrade head
"""

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create enum types
CREATE TYPE IF NOT EXISTS suspension_type_enum AS ENUM ('classes', 'work', 'both');
CREATE TYPE IF NOT EXISTS level_scope_enum AS ENUM ('all', 'public', 'private', 'college', 'k12', 'eccd');
CREATE TYPE IF NOT EXISTS verification_status_enum AS ENUM ('pending', 'verified', 'flagged', 'retracted');
CREATE TYPE IF NOT EXISTS reason_type_enum AS ENUM ('typhoon', 'flooding', 'habagat', 'amihan', 'earthquake', 'health', 'power_outage', 'special_holiday', 'other');
CREATE TYPE IF NOT EXISTS source_type_enum AS ENUM ('deped', 'mmda', 'lgu', 'news', 'pagasa', 'ndrrmc', 'pcoo');
CREATE TYPE IF NOT EXISTS content_type_enum AS ENUM ('html', 'pdf', 'image', 'json');
CREATE TYPE IF NOT EXISTS correlation_type_enum AS ENUM ('confirms', 'contradicts', 'updates');

-- Raw sources table (immutable audit trail)
CREATE TABLE IF NOT EXISTS raw_sources (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source_id VARCHAR(50) NOT NULL,
    source_type VARCHAR(20) NOT NULL,
    source_url TEXT NOT NULL,
    content_type VARCHAR(20),
    raw_content TEXT NOT NULL,
    extracted_text TEXT,
    metadata JSONB,
    scraped_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_raw_sources_source_id ON raw_sources(source_id);
CREATE INDEX IF NOT EXISTS idx_raw_sources_scraped_at ON raw_sources(scraped_at);
CREATE INDEX IF NOT EXISTS idx_raw_sources_metadata ON raw_sources USING GIN(metadata);

-- Suspension announcements table
CREATE TABLE IF NOT EXISTS suspension_announcements (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    raw_source_id UUID REFERENCES raw_sources(id),
    
    -- Location
    region VARCHAR(50) DEFAULT 'NCR',
    city VARCHAR(100) NOT NULL,
    barangays TEXT[],
    
    -- Suspension details
    suspension_type VARCHAR(20) NOT NULL,
    level_scope VARCHAR(50),
    
    -- Timing
    effective_date DATE NOT NULL,
    end_date DATE,
    time_start TIME,
    time_end TIME,
    is_whole_day BOOLEAN DEFAULT true,
    
    -- Context
    reason VARCHAR(100),
    typhoon_name VARCHAR(50),
    signal_level INTEGER,
    
    -- Source tracking
    source_url TEXT NOT NULL,
    source_tier INTEGER NOT NULL,
    announced_at TIMESTAMPTZ,
    
    -- Quality metrics
    confidence_score NUMERIC(3, 2) DEFAULT 0.0,
    verification_status VARCHAR(20) DEFAULT 'pending',
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_suspension_city ON suspension_announcements(city);
CREATE INDEX IF NOT EXISTS idx_suspension_effective_date ON suspension_announcements(effective_date);
CREATE INDEX IF NOT EXISTS idx_suspension_verification ON suspension_announcements(verification_status, confidence_score);
CREATE INDEX IF NOT EXISTS idx_suspension_city_date ON suspension_announcements(city, effective_date);

-- Announcement correlations table
CREATE TABLE IF NOT EXISTS announcement_correlations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    primary_announcement_id UUID NOT NULL REFERENCES suspension_announcements(id),
    correlated_announcement_id UUID NOT NULL REFERENCES suspension_announcements(id),
    correlation_type VARCHAR(20) NOT NULL,
    confidence_delta NUMERIC(3, 2),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT chk_no_self_correlation CHECK (primary_announcement_id != correlated_announcement_id)
);

CREATE INDEX IF NOT EXISTS idx_correlation_primary ON announcement_correlations(primary_announcement_id);
CREATE INDEX IF NOT EXISTS idx_correlation_correlated ON announcement_correlations(correlated_announcement_id);

-- Monitored sources table
CREATE TABLE IF NOT EXISTS monitored_sources (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL,
    source_type VARCHAR(20) NOT NULL,
    tier INTEGER NOT NULL,
    url TEXT NOT NULL,
    scrape_method VARCHAR(20) DEFAULT 'html',
    city VARCHAR(100),
    region VARCHAR(50) DEFAULT 'NCR',
    is_active BOOLEAN DEFAULT true,
    last_scraped_at TIMESTAMPTZ,
    last_success_at TIMESTAMPTZ,
    last_error TEXT,
    consecutive_failures INTEGER DEFAULT 0,
    rate_limit_seconds INTEGER DEFAULT 300,
    last_request_at TIMESTAMPTZ,
    metadata TEXT,
    notes TEXT,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_monitored_source_type ON monitored_sources(source_type);
CREATE INDEX IF NOT EXISTS idx_monitored_tier ON monitored_sources(tier);
CREATE INDEX IF NOT EXISTS idx_monitored_active ON monitored_sources(is_active);

-- API access logs table
CREATE TABLE IF NOT EXISTS api_access_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    endpoint VARCHAR(100),
    query_params JSONB,
    response_size INTEGER,
    client_ip INET,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_api_logs_endpoint ON api_access_logs(endpoint);
CREATE INDEX IF NOT EXISTS idx_api_logs_created_at ON api_access_logs(created_at);

-- Insert default monitored sources (Tier 1)
INSERT INTO monitored_sources (name, source_type, tier, url, scrape_method, region) VALUES
    ('DepEd Central', 'deped', 1, 'https://www.deped.gov.ph/', 'html', 'NCR'),
    ('MMDA', 'mmda', 1, 'https://www.mmda.gov.ph/', 'html', 'NCR'),
    ('NDRRMC Dashboard', 'ndrrmc', 1, 'https://monitoring-dashboard.ndrrmc.gov.ph/', 'html', 'NCR'),
    ('PAGASA', 'pagasa', 1, 'https://www.panahon.gov.ph/', 'html', 'NCR'),
    ('PCOO', 'pcoo', 1, 'https://pco.gov.ph/', 'html', 'NCR')
ON CONFLICT DO NOTHING;

-- Insert default monitored sources (Tier 2 - NCR Cities)
INSERT INTO monitored_sources (name, source_type, tier, url, scrape_method, city, region) VALUES
    ('Quezon City', 'lgu', 2, 'https://quezoncity.gov.ph/', 'html', 'Quezon City', 'NCR'),
    ('Manila', 'lgu', 2, 'https://manila.gov.ph/', 'html', 'Manila', 'NCR'),
    ('Makati', 'lgu', 2, 'https://makati.gov.ph/', 'html', 'Makati', 'NCR'),
    ('Taguig', 'lgu', 2, 'https://taguig.gov.ph/', 'html', 'Taguig', 'NCR'),
    ('Pasig', 'lgu', 2, 'https://pasigcity.gov.ph/', 'html', 'Pasig', 'NCR'),
    ('Mandaluyong', 'lgu', 2, 'https://mandaluyong.gov.ph/', 'html', 'Mandaluyong', 'NCR'),
    ('San Juan', 'lgu', 2, 'https://sanjuan.gov.ph/', 'html', 'San Juan', 'NCR'),
    ('Pasay', 'lgu', 2, 'https://pasaycity.gov.ph/', 'html', 'Pasay', 'NCR'),
    ('Caloocan', 'lgu', 2, 'https://caloocan.gov.ph/', 'html', 'Caloocan', 'NCR'),
    ('Malabon', 'lgu', 2, 'https://malabon.gov.ph/', 'html', 'Malabon', 'NCR'),
    ('Navotas', 'lgu', 2, 'https://navotas.gov.ph/', 'html', 'Navotas', 'NCR'),
    ('Valenzuela', 'lgu', 2, 'https://valenzuela.gov.ph/', 'html', 'Valenzuela', 'NCR'),
    ('Marikina', 'lgu', 2, 'https://marikina.gov.ph/', 'html', 'Marikina', 'NCR'),
    ('Parañaque', 'lgu', 2, 'https://paranaque.gov.ph/', 'html', 'Parañaque', 'NCR'),
    ('Las Piñas', 'lgu', 2, 'https://laspinas.gov.ph/', 'html', 'Las Piñas', 'NCR'),
    ('Muntinlupa', 'lgu', 2, 'https://muntinlupa.gov.ph/', 'html', 'Muntinlupa', 'NCR'),
    ('Pateros', 'lgu', 2, 'https://pateros.gov.ph/', 'html', 'Pateros', 'NCR')
ON CONFLICT DO NOTHING;

-- Insert default monitored sources (Tier 3 - News)
INSERT INTO monitored_sources (name, source_type, tier, url, scrape_method, region) VALUES
    ('ABS-CBN News', 'news', 3, 'https://www.abs-cbn.com/', 'html', 'NCR'),
    ('GMA News', 'news', 3, 'https://www.gmanetwork.com/', 'html', 'NCR'),
    ('Manila Bulletin', 'news', 3, 'https://mb.com.ph/', 'html', 'NCR'),
    ('Philippine News Agency', 'news', 3, 'https://www.pna.gov.ph/', 'html', 'NCR'),
    ('Rappler', 'news', 3, 'https://www.rappler.com/', 'html', 'NCR')
ON CONFLICT DO NOTHING;

-- Create trigger for updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply trigger to tables with updated_at
CREATE TRIGGER update_suspension_announcements_updated_at
    BEFORE UPDATE ON suspension_announcements
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_monitored_sources_updated_at
    BEFORE UPDATE ON monitored_sources
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Create view for active suspensions
CREATE OR REPLACE VIEW active_suspensions AS
SELECT 
    id,
    city,
    barangays,
    suspension_type,
    level_scope,
    effective_date,
    end_date,
    reason,
    typhoon_name,
    signal_level,
    confidence_score,
    verification_status,
    source_url
FROM suspension_announcements
WHERE 
    effective_date >= CURRENT_DATE
    AND verification_status IN ('verified', 'pending')
ORDER BY 
    effective_date ASC,
    confidence_score DESC;

-- Grant permissions (adjust as needed)
-- GRANT SELECT ON ALL TABLES IN SCHEMA public TO pasokwatch_readonly;
-- GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO pasokwatch_readwrite;

COMMENT ON TABLE raw_sources IS 'Immutable audit trail of scraped content';
COMMENT ON TABLE suspension_announcements IS 'Parsed suspension announcements with confidence scoring';
COMMENT ON TABLE announcement_correlations IS 'Cross-source verification tracking';
COMMENT ON TABLE monitored_sources IS 'Tracked data sources with scraping status';
COMMENT ON TABLE api_access_logs IS 'API access logging for monitoring';
