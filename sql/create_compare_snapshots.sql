USE ai_analyzer_db;


CREATE TABLE compare_snapshots(
    snapshot_id CHAR(36) PRIMARY KEY,
    created_time DATETIME NOT NULL,
    snapshot_json JSON NOT NULL
);