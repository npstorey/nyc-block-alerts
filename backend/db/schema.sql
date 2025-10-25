-- NYC Block Alerts Database Schema
-- Requires PostgreSQL with PostGIS extension

-- Enable PostGIS extension
CREATE EXTENSION IF NOT EXISTS postgis;

-- Users table
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(20),
    address VARCHAR(500) NOT NULL,
    normalized_address VARCHAR(500),
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    block_id VARCHAR(100), -- NYC block identifier (first 6 digits of BBL = borough + block)
    bbl VARCHAR(20), -- Full Borough-Block-Lot identifier
    verified BOOLEAN DEFAULT FALSE,
    verification_token VARCHAR(255),
    manage_token VARCHAR(255) UNIQUE, -- Token for manage subscription page
    active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_notified_at TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Activity/Permits table (aggregated from all sources)
CREATE TABLE block_activities (
    id SERIAL PRIMARY KEY,
    source VARCHAR(50) NOT NULL, -- 'construction', 'film', 'event'
    external_id VARCHAR(200), -- permit number or event ID
    activity_type VARCHAR(200), -- specific permit type or event type
    title VARCHAR(500), -- Short title for display
    description TEXT,
    location_address VARCHAR(500),
    location_details TEXT, -- Additional location info (e.g., "between 5th and 6th Ave")
    location_block_id VARCHAR(100), -- Matched block ID
    location_geometry GEOMETRY(Point, 4326), -- WGS84 coordinates (lat/lon)
    location_geometry_nyc GEOMETRY(Point, 2263), -- NYC State Plane coordinates
    start_date TIMESTAMP,
    end_date TIMESTAMP,
    details JSONB, -- Store full permit/event data
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(source, external_id) -- Prevent duplicate activities
);

-- Notifications sent log (for deduplication)
CREATE TABLE notifications_sent (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    activity_id INTEGER REFERENCES block_activities(id) ON DELETE CASCADE,
    sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notification_type VARCHAR(20), -- 'email', 'sms', 'digest'
    UNIQUE(user_id, activity_id, notification_type) -- Prevent duplicate notifications
);

-- ETL job tracking
CREATE TABLE etl_jobs (
    id SERIAL PRIMARY KEY,
    job_type VARCHAR(50) NOT NULL, -- 'construction', 'film', 'event'
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    status VARCHAR(20), -- 'running', 'completed', 'failed'
    records_processed INTEGER DEFAULT 0,
    records_inserted INTEGER DEFAULT 0,
    records_updated INTEGER DEFAULT 0,
    error_message TEXT
);

-- Create indexes for performance
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_verified ON users(verified, active);
CREATE INDEX idx_users_block_id ON users(block_id);
CREATE INDEX idx_users_coords ON users(latitude, longitude);
CREATE INDEX idx_users_verification_token ON users(verification_token);
CREATE INDEX idx_users_manage_token ON users(manage_token);

CREATE INDEX idx_activities_source ON block_activities(source);
CREATE INDEX idx_activities_block_id ON block_activities(location_block_id);
CREATE INDEX idx_activities_dates ON block_activities(start_date, end_date);
CREATE INDEX idx_activities_external_id ON block_activities(external_id);
CREATE INDEX idx_activities_created ON block_activities(created_at DESC);

-- Spatial indexes
CREATE INDEX idx_activities_geometry ON block_activities USING GIST(location_geometry);
CREATE INDEX idx_activities_geometry_nyc ON block_activities USING GIST(location_geometry_nyc);

CREATE INDEX idx_notifications_user ON notifications_sent(user_id);
CREATE INDEX idx_notifications_activity ON notifications_sent(activity_id);
CREATE INDEX idx_notifications_sent_at ON notifications_sent(sent_at DESC);

CREATE INDEX idx_etl_jobs_type_status ON etl_jobs(job_type, status);
CREATE INDEX idx_etl_jobs_completed ON etl_jobs(completed_at DESC);

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Triggers to auto-update updated_at
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_activities_updated_at BEFORE UPDATE ON block_activities
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- View for upcoming activities (useful for queries)
CREATE VIEW upcoming_activities AS
SELECT
    ba.*,
    CASE
        WHEN ba.start_date <= CURRENT_TIMESTAMP AND ba.end_date >= CURRENT_TIMESTAMP THEN 'ongoing'
        WHEN ba.start_date > CURRENT_TIMESTAMP THEN 'upcoming'
        ELSE 'past'
    END as activity_status
FROM block_activities ba
WHERE ba.end_date >= CURRENT_TIMESTAMP OR ba.end_date IS NULL
ORDER BY ba.start_date ASC;

-- View for active users with recent activity on their blocks
CREATE VIEW users_with_pending_notifications AS
SELECT
    u.id,
    u.email,
    u.address,
    u.block_id,
    COUNT(DISTINCT ba.id) as pending_activities_count
FROM users u
LEFT JOIN block_activities ba ON ba.location_block_id = u.block_id
    AND (ba.start_date >= CURRENT_TIMESTAMP
         OR (ba.start_date <= CURRENT_TIMESTAMP AND ba.end_date >= CURRENT_TIMESTAMP))
LEFT JOIN notifications_sent ns ON ns.user_id = u.id AND ns.activity_id = ba.id
WHERE u.verified = TRUE
    AND u.active = TRUE
    AND ns.id IS NULL  -- Activity not yet notified
GROUP BY u.id, u.email, u.address, u.block_id
HAVING COUNT(DISTINCT ba.id) > 0;

-- Comments for documentation
COMMENT ON TABLE users IS 'Stores subscriber information with geocoded addresses';
COMMENT ON TABLE block_activities IS 'All NYC permits and events from Open Data sources';
COMMENT ON TABLE notifications_sent IS 'Log of sent notifications to prevent duplicates';
COMMENT ON TABLE etl_jobs IS 'Tracking for ETL job executions';

COMMENT ON COLUMN users.block_id IS 'First 6 digits of BBL (borough code + block number)';
COMMENT ON COLUMN users.bbl IS 'Full Borough-Block-Lot identifier from NYC Geoclient API';
COMMENT ON COLUMN users.manage_token IS 'Secure token for accessing manage subscription page';
COMMENT ON COLUMN block_activities.location_geometry IS 'WGS84 coordinates for general use';
COMMENT ON COLUMN block_activities.location_geometry_nyc IS 'NYC State Plane coordinates for accurate local spatial queries';
COMMENT ON COLUMN block_activities.details IS 'Full JSON data from source API for reference';
