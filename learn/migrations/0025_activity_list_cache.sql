-- Finished activity lists. Building one reads thousands of rows, and the Free plan allows
-- 5 million rows a day. Showing a stored one reads two.
-- Every change that a list shows raises the version, and a list of an older version is built again.
CREATE TABLE IF NOT EXISTS activity_list_version (
    id      INTEGER PRIMARY KEY CHECK (id = 1),
    version INTEGER NOT NULL
);
INSERT OR IGNORE INTO activity_list_version (id, version) VALUES (1, 1);

CREATE TABLE IF NOT EXISTS activity_list_cache (
    key     TEXT PRIMARY KEY,
    version INTEGER NOT NULL,
    total   INTEGER NOT NULL,
    body    TEXT NOT NULL
);

CREATE TRIGGER IF NOT EXISTS trg_list_activity_added AFTER INSERT ON activities
    BEGIN
      UPDATE activity_list_version SET version=version+1 WHERE id=1;
    END;

CREATE TRIGGER IF NOT EXISTS trg_list_activity_deleted AFTER DELETE ON activities
    BEGIN
      UPDATE activity_list_version SET version=version+1 WHERE id=1;
    END;

CREATE TRIGGER IF NOT EXISTS trg_list_activity_changed AFTER UPDATE ON activities
    BEGIN
      UPDATE activity_list_version SET version=version+1 WHERE id=1;
    END;

CREATE TRIGGER IF NOT EXISTS trg_list_tag_added AFTER INSERT ON activity_tags
    BEGIN
      UPDATE activity_list_version SET version=version+1 WHERE id=1;
    END;

CREATE TRIGGER IF NOT EXISTS trg_list_tag_removed AFTER DELETE ON activity_tags
    BEGIN
      UPDATE activity_list_version SET version=version+1 WHERE id=1;
    END;

CREATE TRIGGER IF NOT EXISTS trg_list_tag_renamed AFTER UPDATE OF name ON tags
    BEGIN
      UPDATE activity_list_version SET version=version+1 WHERE id=1;
    END;

CREATE TRIGGER IF NOT EXISTS trg_list_enrolled AFTER INSERT ON enrollments
    BEGIN
      UPDATE activity_list_version SET version=version+1 WHERE id=1;
    END;

CREATE TRIGGER IF NOT EXISTS trg_list_unenrolled AFTER DELETE ON enrollments
    BEGIN
      UPDATE activity_list_version SET version=version+1 WHERE id=1;
    END;

CREATE TRIGGER IF NOT EXISTS trg_list_enrollment_changed AFTER UPDATE OF status ON enrollments
    BEGIN
      UPDATE activity_list_version SET version=version+1 WHERE id=1;
    END;

CREATE TRIGGER IF NOT EXISTS trg_list_session_added AFTER INSERT ON sessions
    BEGIN
      UPDATE activity_list_version SET version=version+1 WHERE id=1;
    END;

CREATE TRIGGER IF NOT EXISTS trg_list_session_deleted AFTER DELETE ON sessions
    BEGIN
      UPDATE activity_list_version SET version=version+1 WHERE id=1;
    END;

CREATE TRIGGER IF NOT EXISTS trg_list_session_changed AFTER UPDATE OF status ON sessions
    BEGIN
      UPDATE activity_list_version SET version=version+1 WHERE id=1;
    END;

CREATE TRIGGER IF NOT EXISTS trg_list_interest_added AFTER INSERT ON activity_interest
    BEGIN
      UPDATE activity_list_version SET version=version+1 WHERE id=1;
    END;

CREATE TRIGGER IF NOT EXISTS trg_list_interest_removed AFTER DELETE ON activity_interest
    BEGIN
      UPDATE activity_list_version SET version=version+1 WHERE id=1;
    END;

CREATE TRIGGER IF NOT EXISTS trg_list_interest_changed AFTER UPDATE OF status ON activity_interest
    BEGIN
      UPDATE activity_list_version SET version=version+1 WHERE id=1;
    END;

CREATE TRIGGER IF NOT EXISTS trg_list_host_renamed AFTER UPDATE OF name ON users
    BEGIN
      UPDATE activity_list_version SET version=version+1 WHERE id=1;
    END;
