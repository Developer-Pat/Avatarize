-- PostgreSQL Test Database Initialization Script
-- This script runs when the PostgreSQL container starts
-- Creates the necessary tables and indexes for avatarize testing

-- Enable UUID extension if needed
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create avatars table
CREATE TABLE IF NOT EXISTS avatars (
    id SERIAL PRIMARY KEY,
    original_filename TEXT NOT NULL,
    source_image_hash TEXT NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create avatar_variants table
CREATE TABLE IF NOT EXISTS avatar_variants (
    id SERIAL PRIMARY KEY,
    avatar_id INTEGER NOT NULL,
    size_type TEXT NOT NULL,
    width INTEGER NOT NULL,
    height INTEGER NOT NULL,
    image_data BYTEA NOT NULL,
    file_size INTEGER NOT NULL,
    format TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (avatar_id) REFERENCES avatars(id) ON DELETE CASCADE,
    UNIQUE(avatar_id, size_type)
);

-- Create avatar_metadata table
CREATE TABLE IF NOT EXISTS avatar_metadata (
    avatar_id INTEGER NOT NULL,
    key TEXT NOT NULL,
    value TEXT NOT NULL,
    FOREIGN KEY (avatar_id) REFERENCES avatars(id) ON DELETE CASCADE,
    PRIMARY KEY (avatar_id, key)
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_avatars_hash ON avatars(source_image_hash);
CREATE INDEX IF NOT EXISTS idx_variants_avatar_id ON avatar_variants(avatar_id);
CREATE INDEX IF NOT EXISTS idx_variants_size_type ON avatar_variants(size_type);
CREATE INDEX IF NOT EXISTS idx_metadata_avatar_id ON avatar_metadata(avatar_id);

-- Create function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create trigger for avatars table
DROP TRIGGER IF EXISTS update_avatars_updated_at ON avatars;
CREATE TRIGGER update_avatars_updated_at
    BEFORE UPDATE ON avatars
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Create test data for development (optional)
-- INSERT INTO avatars (original_filename, source_image_hash) VALUES 
-- ('test_avatar.jpg', 'test_hash_123');

-- Grant permissions (if using separate test user)
-- GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO test_user;
-- GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO test_user;

-- Log initialization completion
DO $$
BEGIN
    RAISE NOTICE 'Avatarize test database initialized successfully at %', NOW();
END $$;