-- Run ONCE on your existing MySQL database (back it up first!):
--   mysql -u job -p jobportal < migrations/001_security_and_integrity.sql
-- (Fresh databases don't need this: the app creates the tables itself.)

USE jobportal;

-- 1. A candidate can apply to a job only once.
--    Remove any existing duplicates first (keeps the earliest application).
DELETE a1 FROM applications a1
JOIN applications a2
  ON a1.job_id = a2.job_id
 AND a1.candidate_id = a2.candidate_id
 AND a1.application_id > a2.application_id;

ALTER TABLE applications
  ADD CONSTRAINT uq_application_job_candidate UNIQUE (job_id, candidate_id);

-- 2. New applications start as 'Applied' (was 'Not Applied')
ALTER TABLE applications ALTER COLUMN status SET DEFAULT 'Applied';

-- 3. Index for the job list (open jobs, newest first)
CREATE INDEX ix_jobs_status_posted_on ON jobs (status, posted_on);

-- 4. One-time password reset tokens (only a hash of each token is stored)
CREATE TABLE IF NOT EXISTS password_resets (
    reset_id    INT AUTO_INCREMENT PRIMARY KEY,
    role        VARCHAR(10) NOT NULL,
    account_id  INT NOT NULL,
    token_hash  VARCHAR(64) NOT NULL,
    expires_at  DATETIME NOT NULL,
    used_at     DATETIME NULL,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_password_resets_token_hash (token_hash)
);
