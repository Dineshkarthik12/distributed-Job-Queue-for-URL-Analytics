CREATE TABLE IF NOT EXISTS users (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  email VARCHAR(255) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS links (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id BIGINT NOT NULL,
  short_code VARCHAR(32) NOT NULL,
  original_url TEXT NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT uq_links_short_code UNIQUE (short_code),
  CONSTRAINT fk_links_user FOREIGN KEY (user_id) REFERENCES users(id),
  INDEX idx_links_short_code (short_code),
  INDEX idx_links_user_id (user_id)
) ENGINE=InnoDB;

-- Note: FK omitted because MySQL does not support foreign keys on partitioned tables.
-- Composite PK required because MySQL needs the partition column in the primary key.
CREATE TABLE IF NOT EXISTS click_events (
  id BIGINT NOT NULL AUTO_INCREMENT,
  link_id BIGINT NOT NULL,
  clicked_at DATETIME NOT NULL,
  ip VARCHAR(64) NOT NULL,
  device VARCHAR(128) NOT NULL,
  user_agent TEXT NOT NULL,
  PRIMARY KEY (id, clicked_at),
  INDEX idx_click_events_link_id_ts (link_id, clicked_at),
  INDEX idx_click_events_clicked_at (clicked_at)
) ENGINE=InnoDB
PARTITION BY RANGE (TO_DAYS(clicked_at)) (
  PARTITION p0 VALUES LESS THAN (TO_DAYS('2026-01-01')),
  PARTITION p1 VALUES LESS THAN MAXVALUE
);

CREATE TABLE IF NOT EXISTS link_stats (
  link_id BIGINT PRIMARY KEY,
  total_clicks BIGINT NOT NULL DEFAULT 0,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_link_stats_link FOREIGN KEY (link_id) REFERENCES links(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS daily_link_stats (
  link_id BIGINT NOT NULL,
  day DATE NOT NULL,
  clicks BIGINT NOT NULL DEFAULT 0,
  PRIMARY KEY (link_id, day),
  CONSTRAINT fk_daily_link_stats_link FOREIGN KEY (link_id) REFERENCES links(id),
  INDEX idx_daily_link_stats_date (day)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS jobs (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id BIGINT NOT NULL,
  type VARCHAR(64) NOT NULL,
  payload JSON NOT NULL,
  status VARCHAR(32) NOT NULL DEFAULT 'queued',
  retry_count INT NOT NULL DEFAULT 0,
  max_retries INT NOT NULL DEFAULT 5,
  version INT NOT NULL DEFAULT 1,
  idempotency_key VARCHAR(128) NOT NULL,
  next_retry_at DATETIME NULL,
  last_error TEXT NULL,
  locked_at DATETIME NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_jobs_user FOREIGN KEY (user_id) REFERENCES users(id),
  CONSTRAINT uq_jobs_idempotency_key UNIQUE (idempotency_key),
  INDEX idx_jobs_status_created_at (status, created_at),
  INDEX idx_jobs_user_id (user_id)
) ENGINE=InnoDB;
