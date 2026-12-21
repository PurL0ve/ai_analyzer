USE ai_analyzer_db;

CREATE TABLE profile_versions(
    id INT AUTO_INCREMENT PRIMARY KEY,
    excerpt TEXT NOT NULL,
    item TEXT NOT NULL,
    source TEXT NOT NULL,
    skills JSON NOT NULL,
    evidence JSON NOT NULL
);