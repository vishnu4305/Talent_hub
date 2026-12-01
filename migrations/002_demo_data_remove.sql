-- Removes everything added by 002_demo_data.sql (accounts whose username starts with demo_).
-- Real users are untouched. Their saved/applied entries pointing at demo jobs are cleaned up too.
--     mysql -u job -p jobportal < migrations/002_demo_data_remove.sql
USE jobportal;

DELETE t FROM tracked_jobs t JOIN candidates c ON c.candidate_id = t.candidate_id WHERE c.username LIKE 'demo\_%';

-- a real candidate's tracker row for a demo job stays, but loses its link to the (deleted) job
UPDATE tracked_jobs t JOIN jobs j ON j.job_id = t.job_id JOIN employees e ON e.employee_id = j.employee_id
   SET t.job_id = NULL WHERE e.username LIKE 'demo\_%';

DELETE a FROM applications a JOIN candidates c ON c.candidate_id = a.candidate_id WHERE c.username LIKE 'demo\_%';
DELETE a FROM applications a JOIN jobs j ON j.job_id = a.job_id JOIN employees e ON e.employee_id = j.employee_id WHERE e.username LIKE 'demo\_%';
DELETE j FROM jobs j JOIN employees e ON e.employee_id = j.employee_id WHERE e.username LIKE 'demo\_%';

DELETE FROM password_resets
 WHERE (role = 'candidate' AND account_id IN (SELECT candidate_id FROM candidates WHERE username LIKE 'demo\_%'))
    OR (role = 'employer'  AND account_id IN (SELECT employee_id  FROM employees  WHERE username LIKE 'demo\_%'));

DELETE FROM candidates WHERE username LIKE 'demo\_%';
DELETE FROM employees  WHERE username LIKE 'demo\_%';
