-- Define ENUM types for data validation and consistency
CREATE TYPE data_asset_status AS ENUM (
    'uploaded',
    'preprocessing',
    'awaiting_labeling',
    'labeling',
    'labeled',
    'exporting',
    'completed',
    'quarantined'
);

CREATE TYPE data_asset_type AS ENUM (
    'audio',
    'document',
    'text',
    'image',
    'log'
);

CREATE TYPE data_sector AS ENUM (
    'finance',
    'healthcare',
    'transport',
    'judiciary',
    'general'
);

-- Main table to track all data assets
CREATE TABLE data_assets (
    asset_id SERIAL PRIMARY KEY,
    source_path VARCHAR(1024) NOT NULL UNIQUE, -- Full path to the object in MinIO (e.g., s3://raw-data/...)
    asset_checksum VARCHAR(64), -- MD5 or SHA256 checksum for integrity checks
    
    -- Categorization
    asset_type data_asset_type NOT NULL,
    sector data_sector NOT NULL DEFAULT 'general',
    
    -- Status and Workflow
    status data_asset_status NOT NULL DEFAULT 'uploaded',
    label_studio_project_id INT,
    label_studio_task_id INT,

    -- Metadata
    metadata JSONB, -- For flexible fields like audio duration, document page count, etc.
    
    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Trigger to automatically update the 'updated_at' timestamp
CREATE OR REPLACE FUNCTION trigger_set_timestamp()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER set_timestamp
BEFORE UPDATE ON data_assets
FOR EACH ROW
EXECUTE PROCEDURE trigger_set_timestamp();

-- Create indexes for faster queries on frequently filtered columns
CREATE INDEX idx_data_assets_status ON data_assets(status);
CREATE INDEX idx_data_assets_type ON data_assets(asset_type);
CREATE INDEX idx_data_assets_sector ON data_assets(sector);

COMMENT ON COLUMN data_assets.source_path IS 'Full S3 path to the raw data file in MinIO.';
COMMENT ON COLUMN data_assets.status IS 'Current stage of the asset in the processing pipeline.';
COMMENT ON COLUMN data_assets.label_studio_project_id IS 'Foreign key linking to the project in Label Studio.';
