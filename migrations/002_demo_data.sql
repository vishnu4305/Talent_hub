-- =====================================================================
-- 002_demo_data.sql  -  OPTIONAL demo content for trying out the UI
--
-- Adds 5 companies, 30 jobs, 3 candidates, applications in every status and a
-- populated job tracker, so job filters, pagination, the tracker board and the
-- applicant filters have something to show.
--
-- Run AFTER 001_security_and_integrity.sql:
--     mysql -u job -p jobportal < migrations/002_demo_data.sql
-- Safe to run more than once (it never duplicates rows).
-- Remove everything again with 002_demo_data_remove.sql.
--
-- Demo logins (password for all of them: Demo@12345)
--   candidates: demo_aisha (busiest tracker), demo_rahul, demo_meera
--   employers : demo_technova (3 applicants on one job), demo_brightpath,
--               demo_cloudkart, demo_medicore, demo_finedge
-- Everything is plain ASCII so it works with any table charset.
-- =====================================================================

USE jobportal;

-- Employers
INSERT IGNORE INTO employees (company_name, username, password, email, phone) VALUES ('TechNova Solutions', 'demo_technova', '$argon2id$v=19$m=65536,t=3,p=4$Rrl1dkePDwyGOIFwW3cAEA$L8eiqa06pTJylm4iwMwd8HaVrXRII4r5WXN8Gg8JpqQ', 'hr@technova.demo.test', '9000000001');
INSERT IGNORE INTO employees (company_name, username, password, email, phone) VALUES ('BrightPath Analytics', 'demo_brightpath', '$argon2id$v=19$m=65536,t=3,p=4$Rrl1dkePDwyGOIFwW3cAEA$L8eiqa06pTJylm4iwMwd8HaVrXRII4r5WXN8Gg8JpqQ', 'hr@brightpath.demo.test', '9000000002');
INSERT IGNORE INTO employees (company_name, username, password, email, phone) VALUES ('CloudKart Retail', 'demo_cloudkart', '$argon2id$v=19$m=65536,t=3,p=4$Rrl1dkePDwyGOIFwW3cAEA$L8eiqa06pTJylm4iwMwd8HaVrXRII4r5WXN8Gg8JpqQ', 'hr@cloudkart.demo.test', '9000000003');
INSERT IGNORE INTO employees (company_name, username, password, email, phone) VALUES ('MediCore Health', 'demo_medicore', '$argon2id$v=19$m=65536,t=3,p=4$Rrl1dkePDwyGOIFwW3cAEA$L8eiqa06pTJylm4iwMwd8HaVrXRII4r5WXN8Gg8JpqQ', 'hr@medicore.demo.test', '9000000004');
INSERT IGNORE INTO employees (company_name, username, password, email, phone) VALUES ('FinEdge Capital', 'demo_finedge', '$argon2id$v=19$m=65536,t=3,p=4$Rrl1dkePDwyGOIFwW3cAEA$L8eiqa06pTJylm4iwMwd8HaVrXRII4r5WXN8Gg8JpqQ', 'hr@finedge.demo.test', '9000000005');

-- Candidates
INSERT IGNORE INTO candidates (full_name, username, password, email, phone, skills, experience_years) VALUES ('Aisha Khan', 'demo_aisha', '$argon2id$v=19$m=65536,t=3,p=4$Rrl1dkePDwyGOIFwW3cAEA$L8eiqa06pTJylm4iwMwd8HaVrXRII4r5WXN8Gg8JpqQ', 'aisha@demo.test', '9100000001', 'Python, FastAPI, SQL, React', 1);
INSERT IGNORE INTO candidates (full_name, username, password, email, phone, skills, experience_years) VALUES ('Rahul Verma', 'demo_rahul', '$argon2id$v=19$m=65536,t=3,p=4$Rrl1dkePDwyGOIFwW3cAEA$L8eiqa06pTJylm4iwMwd8HaVrXRII4r5WXN8Gg8JpqQ', 'rahul@demo.test', '9100000002', 'Java, Spring Boot, MySQL', 0);
INSERT IGNORE INTO candidates (full_name, username, password, email, phone, skills, experience_years) VALUES ('Meera Nair', 'demo_meera', '$argon2id$v=19$m=65536,t=3,p=4$Rrl1dkePDwyGOIFwW3cAEA$L8eiqa06pTJylm4iwMwd8HaVrXRII4r5WXN8Gg8JpqQ', 'meera@demo.test', '9100000003', 'UI/UX, Figma, HTML, CSS, JavaScript', 2);

-- Jobs (skipped if the same employer already has a job with that title)
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Python Backend Developer', 'Build and maintain FastAPI services backed by MySQL. You will design REST APIs, write tests and review code. Experience with SQLAlchemy is a plus.', 'Hyderabad', 'Full Time', '6-9 LPA', 'Open', NOW() - INTERVAL 0 DAY
FROM employees e WHERE e.username = 'demo_technova'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Python Backend Developer');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'React Frontend Developer', 'Create responsive interfaces in React and work closely with designers. Good HTML, CSS and JavaScript fundamentals required.', 'Bengaluru', 'Full Time', '5-8 LPA', 'Open', NOW() - INTERVAL 2 DAY
FROM employees e WHERE e.username = 'demo_technova'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'React Frontend Developer');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Software Engineering Intern', 'Six-month internship on our platform team. You will pair with a mentor and ship real features. Freshers welcome.', 'Hyderabad', 'Internship', '15k-20k / month', 'Open', NOW() - INTERVAL 1 DAY
FROM employees e WHERE e.username = 'demo_technova'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Software Engineering Intern');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'DevOps Engineer', 'Own our CI/CD pipelines, containers and monitoring. Experience with Docker and GitHub Actions expected.', 'Pune', 'Full Time', '8-12 LPA', 'Open', NOW() - INTERVAL 9 DAY
FROM employees e WHERE e.username = 'demo_technova'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'DevOps Engineer');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'QA Automation Engineer', 'Six-month contract to build automated test suites for web and API products using Python and Playwright.', 'Remote', 'Contract', '50k-70k / month', 'Open', NOW() - INTERVAL 15 DAY
FROM employees e WHERE e.username = 'demo_technova'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'QA Automation Engineer');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Technical Writer', 'Write clear developer documentation, tutorials and release notes. Ability to read code is a plus.', 'Remote', 'Part Time', '20k-30k / month', 'Open', NOW() - INTERVAL 33 DAY
FROM employees e WHERE e.username = 'demo_technova'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Technical Writer');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Data Analyst', 'Turn business questions into SQL queries and dashboards. Strong Excel and SQL skills required, Python preferred.', 'Bengaluru', 'Full Time', '4-7 LPA', 'Open', NOW() - INTERVAL 1 DAY
FROM employees e WHERE e.username = 'demo_brightpath'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Data Analyst');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Machine Learning Engineer', 'Train, evaluate and deploy ML models for forecasting and recommendations. Python, scikit-learn and cloud experience.', 'Hyderabad', 'Full Time', '10-16 LPA', 'Open', NOW() - INTERVAL 4 DAY
FROM employees e WHERE e.username = 'demo_brightpath'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Machine Learning Engineer');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Business Intelligence Intern', 'Support our BI team with reports and dashboards. Learn Power BI and SQL on the job.', 'Chennai', 'Internship', '12k-18k / month', 'Open', NOW() - INTERVAL 6 DAY
FROM employees e WHERE e.username = 'demo_brightpath'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Business Intelligence Intern');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Data Engineer', 'Design reliable data pipelines and warehouse models. Experience with Python, SQL and Airflow.', 'Pune', 'Full Time', '9-14 LPA', 'Open', NOW() - INTERVAL 12 DAY
FROM employees e WHERE e.username = 'demo_brightpath'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Data Engineer');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Statistician', 'Contract role designing experiments and analysing results for client projects. Strong statistics background.', 'Remote', 'Contract', '60k-80k / month', 'Open', NOW() - INTERVAL 20 DAY
FROM employees e WHERE e.username = 'demo_brightpath'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Statistician');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Junior Data Analyst', 'Entry-level role cleaning data, building reports and presenting insights to stakeholders.', 'Hyderabad', 'Full Time', '3-5 LPA', 'Open', NOW() - INTERVAL 40 DAY
FROM employees e WHERE e.username = 'demo_brightpath'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Junior Data Analyst');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Full Stack Developer', 'Work across our React storefront and Node.js services. You will own features from idea to production.', 'Bengaluru', 'Full Time', '7-11 LPA', 'Open', NOW() - INTERVAL 0 DAY
FROM employees e WHERE e.username = 'demo_cloudkart'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Full Stack Developer');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'UI/UX Designer', 'Design intuitive shopping experiences, run user research and maintain our design system in Figma.', 'Mumbai', 'Full Time', '5-9 LPA', 'Open', NOW() - INTERVAL 3 DAY
FROM employees e WHERE e.username = 'demo_cloudkart'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'UI/UX Designer');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Product Management Intern', 'Assist product managers with research, specs and analytics. Great for curious, structured thinkers.', 'Bengaluru', 'Internship', '20k-25k / month', 'Open', NOW() - INTERVAL 5 DAY
FROM employees e WHERE e.username = 'demo_cloudkart'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Product Management Intern');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Customer Support Associate', 'Help shoppers by chat and email. Clear written English and a friendly attitude required.', 'Hyderabad', 'Part Time', '15k-22k / month', 'Open', NOW() - INTERVAL 8 DAY
FROM employees e WHERE e.username = 'demo_cloudkart'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Customer Support Associate');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Mobile App Developer', 'Build and improve our Android and iOS apps using Flutter. Strong problem-solving skills expected.', 'Pune', 'Full Time', '6-10 LPA', 'Open', NOW() - INTERVAL 18 DAY
FROM employees e WHERE e.username = 'demo_cloudkart'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Mobile App Developer');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Content Marketing Specialist', 'Plan and write blog posts, newsletters and landing pages that grow organic traffic.', 'Remote', 'Contract', '35k-50k / month', 'Open', NOW() - INTERVAL 27 DAY
FROM employees e WHERE e.username = 'demo_cloudkart'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Content Marketing Specialist');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Healthcare Data Analyst', 'Analyse patient-flow and operations data to help hospitals improve care. SQL and visualisation skills.', 'Chennai', 'Full Time', '5-8 LPA', 'Open', NOW() - INTERVAL 2 DAY
FROM employees e WHERE e.username = 'demo_medicore'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Healthcare Data Analyst');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Backend Java Developer', 'Develop secure Spring Boot services for our clinical platform. Knowledge of MySQL and REST APIs.', 'Hyderabad', 'Full Time', '6-10 LPA', 'Open', NOW() - INTERVAL 7 DAY
FROM employees e WHERE e.username = 'demo_medicore'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Backend Java Developer');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Medical Coding Trainee', 'Three-month paid training in medical coding. Life-science graduates preferred.', 'Hyderabad', 'Internship', '10k-14k / month', 'Open', NOW() - INTERVAL 10 DAY
FROM employees e WHERE e.username = 'demo_medicore'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Medical Coding Trainee');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Clinical Software Tester', 'Test clinical workflow software against requirements and document defects clearly.', 'Pune', 'Contract', '45k-60k / month', 'Open', NOW() - INTERVAL 14 DAY
FROM employees e WHERE e.username = 'demo_medicore'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Clinical Software Tester');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'IT Support Engineer', 'Provide first and second line support for hospital staff, including hardware and network issues.', 'Delhi', 'Full Time', '3-5 LPA', 'Open', NOW() - INTERVAL 22 DAY
FROM employees e WHERE e.username = 'demo_medicore'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'IT Support Engineer');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Data Entry Operator', 'Part-time role entering and verifying patient records accurately. Fast, careful typing required.', 'Delhi', 'Part Time', '10k-15k / month', 'Open', NOW() - INTERVAL 45 DAY
FROM employees e WHERE e.username = 'demo_medicore'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Data Entry Operator');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Risk Analyst', 'Assess credit and market risk using statistical models and report findings to leadership.', 'Mumbai', 'Full Time', '8-12 LPA', 'Open', NOW() - INTERVAL 1 DAY
FROM employees e WHERE e.username = 'demo_finedge'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Risk Analyst');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Fintech Backend Developer', 'Build payment and ledger services in Python. Focus on correctness, security and performance.', 'Bengaluru', 'Full Time', '10-15 LPA', 'Open', NOW() - INTERVAL 3 DAY
FROM employees e WHERE e.username = 'demo_finedge'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Fintech Backend Developer');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Finance Intern', 'Support our finance team with reconciliations, reporting and financial modelling.', 'Mumbai', 'Internship', '18k-25k / month', 'Open', NOW() - INTERVAL 11 DAY
FROM employees e WHERE e.username = 'demo_finedge'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Finance Intern');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Security Engineer', 'Protect our platform through threat modelling, code review and incident response.', 'Hyderabad', 'Full Time', '12-18 LPA', 'Open', NOW() - INTERVAL 16 DAY
FROM employees e WHERE e.username = 'demo_finedge'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Security Engineer');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Compliance Associate', 'Help maintain regulatory documentation and monitor policy adherence.', 'Delhi', 'Part Time', '25k-35k / month', 'Open', NOW() - INTERVAL 25 DAY
FROM employees e WHERE e.username = 'demo_finedge'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Compliance Associate');
INSERT INTO jobs (employee_id, title, description, location, job_type, salary, status, posted_on)
SELECT e.employee_id, 'Cloud Architect', 'Design secure, scalable cloud architecture for our trading platform. Multi-year AWS experience.', 'Remote', 'Contract', '1.2-1.6L / month', 'Open', NOW() - INTERVAL 35 DAY
FROM employees e WHERE e.username = 'demo_finedge'
AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.employee_id = e.employee_id AND j.title = 'Cloud Architect');

-- Applications
INSERT INTO applications (job_id, candidate_id, status, applied_on)
SELECT j.job_id, c.candidate_id, 'Shortlisted', NOW() - INTERVAL 5 DAY
FROM jobs j JOIN employees e ON e.employee_id = j.employee_id JOIN candidates c ON c.username = 'demo_aisha'
WHERE e.username = 'demo_technova' AND j.title = 'Python Backend Developer'
AND NOT EXISTS (SELECT 1 FROM applications a WHERE a.job_id = j.job_id AND a.candidate_id = c.candidate_id);
INSERT INTO applications (job_id, candidate_id, status, applied_on)
SELECT j.job_id, c.candidate_id, 'Applied', NOW() - INTERVAL 3 DAY
FROM jobs j JOIN employees e ON e.employee_id = j.employee_id JOIN candidates c ON c.username = 'demo_aisha'
WHERE e.username = 'demo_technova' AND j.title = 'React Frontend Developer'
AND NOT EXISTS (SELECT 1 FROM applications a WHERE a.job_id = j.job_id AND a.candidate_id = c.candidate_id);
INSERT INTO applications (job_id, candidate_id, status, applied_on)
SELECT j.job_id, c.candidate_id, 'Hired', NOW() - INTERVAL 2 DAY
FROM jobs j JOIN employees e ON e.employee_id = j.employee_id JOIN candidates c ON c.username = 'demo_aisha'
WHERE e.username = 'demo_cloudkart' AND j.title = 'Full Stack Developer'
AND NOT EXISTS (SELECT 1 FROM applications a WHERE a.job_id = j.job_id AND a.candidate_id = c.candidate_id);
INSERT INTO applications (job_id, candidate_id, status, applied_on)
SELECT j.job_id, c.candidate_id, 'Rejected', NOW() - INTERVAL 6 DAY
FROM jobs j JOIN employees e ON e.employee_id = j.employee_id JOIN candidates c ON c.username = 'demo_aisha'
WHERE e.username = 'demo_finedge' AND j.title = 'Fintech Backend Developer'
AND NOT EXISTS (SELECT 1 FROM applications a WHERE a.job_id = j.job_id AND a.candidate_id = c.candidate_id);
INSERT INTO applications (job_id, candidate_id, status, applied_on)
SELECT j.job_id, c.candidate_id, 'Applied', NOW() - INTERVAL 2 DAY
FROM jobs j JOIN employees e ON e.employee_id = j.employee_id JOIN candidates c ON c.username = 'demo_aisha'
WHERE e.username = 'demo_brightpath' AND j.title = 'Machine Learning Engineer'
AND NOT EXISTS (SELECT 1 FROM applications a WHERE a.job_id = j.job_id AND a.candidate_id = c.candidate_id);
INSERT INTO applications (job_id, candidate_id, status, applied_on)
SELECT j.job_id, c.candidate_id, 'Shortlisted', NOW() - INTERVAL 4 DAY
FROM jobs j JOIN employees e ON e.employee_id = j.employee_id JOIN candidates c ON c.username = 'demo_aisha'
WHERE e.username = 'demo_medicore' AND j.title = 'Backend Java Developer'
AND NOT EXISTS (SELECT 1 FROM applications a WHERE a.job_id = j.job_id AND a.candidate_id = c.candidate_id);
INSERT INTO applications (job_id, candidate_id, status, applied_on)
SELECT j.job_id, c.candidate_id, 'Applied', NOW() - INTERVAL 1 DAY
FROM jobs j JOIN employees e ON e.employee_id = j.employee_id JOIN candidates c ON c.username = 'demo_rahul'
WHERE e.username = 'demo_technova' AND j.title = 'Python Backend Developer'
AND NOT EXISTS (SELECT 1 FROM applications a WHERE a.job_id = j.job_id AND a.candidate_id = c.candidate_id);
INSERT INTO applications (job_id, candidate_id, status, applied_on)
SELECT j.job_id, c.candidate_id, 'Shortlisted', NOW() - INTERVAL 3 DAY
FROM jobs j JOIN employees e ON e.employee_id = j.employee_id JOIN candidates c ON c.username = 'demo_rahul'
WHERE e.username = 'demo_medicore' AND j.title = 'Backend Java Developer'
AND NOT EXISTS (SELECT 1 FROM applications a WHERE a.job_id = j.job_id AND a.candidate_id = c.candidate_id);
INSERT INTO applications (job_id, candidate_id, status, applied_on)
SELECT j.job_id, c.candidate_id, 'Applied', NOW() - INTERVAL 2 DAY
FROM jobs j JOIN employees e ON e.employee_id = j.employee_id JOIN candidates c ON c.username = 'demo_rahul'
WHERE e.username = 'demo_finedge' AND j.title = 'Fintech Backend Developer'
AND NOT EXISTS (SELECT 1 FROM applications a WHERE a.job_id = j.job_id AND a.candidate_id = c.candidate_id);
INSERT INTO applications (job_id, candidate_id, status, applied_on)
SELECT j.job_id, c.candidate_id, 'Rejected', NOW() - INTERVAL 7 DAY
FROM jobs j JOIN employees e ON e.employee_id = j.employee_id JOIN candidates c ON c.username = 'demo_rahul'
WHERE e.username = 'demo_technova' AND j.title = 'DevOps Engineer'
AND NOT EXISTS (SELECT 1 FROM applications a WHERE a.job_id = j.job_id AND a.candidate_id = c.candidate_id);
INSERT INTO applications (job_id, candidate_id, status, applied_on)
SELECT j.job_id, c.candidate_id, 'Applied', NOW() - INTERVAL 2 DAY
FROM jobs j JOIN employees e ON e.employee_id = j.employee_id JOIN candidates c ON c.username = 'demo_meera'
WHERE e.username = 'demo_technova' AND j.title = 'Python Backend Developer'
AND NOT EXISTS (SELECT 1 FROM applications a WHERE a.job_id = j.job_id AND a.candidate_id = c.candidate_id);
INSERT INTO applications (job_id, candidate_id, status, applied_on)
SELECT j.job_id, c.candidate_id, 'Shortlisted', NOW() - INTERVAL 2 DAY
FROM jobs j JOIN employees e ON e.employee_id = j.employee_id JOIN candidates c ON c.username = 'demo_meera'
WHERE e.username = 'demo_cloudkart' AND j.title = 'UI/UX Designer'
AND NOT EXISTS (SELECT 1 FROM applications a WHERE a.job_id = j.job_id AND a.candidate_id = c.candidate_id);
INSERT INTO applications (job_id, candidate_id, status, applied_on)
SELECT j.job_id, c.candidate_id, 'Applied', NOW() - INTERVAL 4 DAY
FROM jobs j JOIN employees e ON e.employee_id = j.employee_id JOIN candidates c ON c.username = 'demo_meera'
WHERE e.username = 'demo_cloudkart' AND j.title = 'Product Management Intern'
AND NOT EXISTS (SELECT 1 FROM applications a WHERE a.job_id = j.job_id AND a.candidate_id = c.candidate_id);

-- Tracker rows for those applications (same status mapping the app uses)
INSERT IGNORE INTO tracked_jobs (candidate_id, job_id, company, role, source, status, applied_date)
SELECT a.candidate_id, a.job_id, e.company_name, j.title, 'Portal',
       CASE a.status WHEN 'Applied' THEN 'Applied' WHEN 'Shortlisted' THEN 'Interview'
                     WHEN 'Hired' THEN 'Offer' WHEN 'Rejected' THEN 'Rejected' END,
       DATE(a.applied_on)
FROM applications a
JOIN candidates c ON c.candidate_id = a.candidate_id
JOIN jobs j ON j.job_id = a.job_id
JOIN employees e ON e.employee_id = j.employee_id
WHERE c.username LIKE 'demo\_%' AND a.status IN ('Applied','Shortlisted','Hired','Rejected');

-- Wishlist (saved) portal jobs
INSERT IGNORE INTO tracked_jobs (candidate_id, job_id, company, role, source, status)
SELECT c.candidate_id, j.job_id, e.company_name, j.title, 'Portal', 'Wishlist'
FROM jobs j JOIN employees e ON e.employee_id = j.employee_id JOIN candidates c ON c.username = 'demo_aisha'
WHERE e.username = 'demo_cloudkart' AND j.title = 'UI/UX Designer';
INSERT IGNORE INTO tracked_jobs (candidate_id, job_id, company, role, source, status)
SELECT c.candidate_id, j.job_id, e.company_name, j.title, 'Portal', 'Wishlist'
FROM jobs j JOIN employees e ON e.employee_id = j.employee_id JOIN candidates c ON c.username = 'demo_aisha'
WHERE e.username = 'demo_technova' AND j.title = 'DevOps Engineer';
INSERT IGNORE INTO tracked_jobs (candidate_id, job_id, company, role, source, status)
SELECT c.candidate_id, j.job_id, e.company_name, j.title, 'Portal', 'Wishlist'
FROM jobs j JOIN employees e ON e.employee_id = j.employee_id JOIN candidates c ON c.username = 'demo_rahul'
WHERE e.username = 'demo_brightpath' AND j.title = 'Data Engineer';

-- External jobs the candidates track by hand
INSERT INTO tracked_jobs (candidate_id, company, role, source, status, applied_date, notes)
SELECT c.candidate_id, 'Zoho', 'Software Developer', 'LinkedIn', 'Interview', CURDATE() - INTERVAL 5 DAY, 'Round 2 on Friday'
FROM candidates c WHERE c.username = 'demo_aisha'
AND NOT EXISTS (SELECT 1 FROM tracked_jobs t WHERE t.candidate_id = c.candidate_id AND t.job_id IS NULL AND t.company = 'Zoho' AND t.role = 'Software Developer');
INSERT INTO tracked_jobs (candidate_id, company, role, source, status, applied_date, notes)
SELECT c.candidate_id, 'Freshworks', 'Backend Engineer', 'Naukri', 'Applied', CURDATE() - INTERVAL 3 DAY, 'Referred by a friend'
FROM candidates c WHERE c.username = 'demo_aisha'
AND NOT EXISTS (SELECT 1 FROM tracked_jobs t WHERE t.candidate_id = c.candidate_id AND t.job_id IS NULL AND t.company = 'Freshworks' AND t.role = 'Backend Engineer');
INSERT INTO tracked_jobs (candidate_id, company, role, source, status, applied_date, notes)
SELECT c.candidate_id, 'Razorpay', 'SDE Intern', 'Company site', 'Wishlist', NULL, 'Apply before month end'
FROM candidates c WHERE c.username = 'demo_aisha'
AND NOT EXISTS (SELECT 1 FROM tracked_jobs t WHERE t.candidate_id = c.candidate_id AND t.job_id IS NULL AND t.company = 'Razorpay' AND t.role = 'SDE Intern');
INSERT INTO tracked_jobs (candidate_id, company, role, source, status, applied_date, notes)
SELECT c.candidate_id, 'Swiggy', 'Data Analyst', 'Indeed', 'Offer', CURDATE() - INTERVAL 12 DAY, 'Negotiating salary'
FROM candidates c WHERE c.username = 'demo_aisha'
AND NOT EXISTS (SELECT 1 FROM tracked_jobs t WHERE t.candidate_id = c.candidate_id AND t.job_id IS NULL AND t.company = 'Swiggy' AND t.role = 'Data Analyst');
INSERT INTO tracked_jobs (candidate_id, company, role, source, status, applied_date, notes)
SELECT c.candidate_id, 'Flipkart', 'Frontend Engineer', 'LinkedIn', 'Rejected', CURDATE() - INTERVAL 20 DAY, 'Try again in 6 months'
FROM candidates c WHERE c.username = 'demo_aisha'
AND NOT EXISTS (SELECT 1 FROM tracked_jobs t WHERE t.candidate_id = c.candidate_id AND t.job_id IS NULL AND t.company = 'Flipkart' AND t.role = 'Frontend Engineer');
INSERT INTO tracked_jobs (candidate_id, company, role, source, status, applied_date, notes)
SELECT c.candidate_id, 'Infosys', 'Systems Engineer', 'Naukri', 'Applied', CURDATE() - INTERVAL 8 DAY, NULL
FROM candidates c WHERE c.username = 'demo_aisha'
AND NOT EXISTS (SELECT 1 FROM tracked_jobs t WHERE t.candidate_id = c.candidate_id AND t.job_id IS NULL AND t.company = 'Infosys' AND t.role = 'Systems Engineer');
INSERT INTO tracked_jobs (candidate_id, company, role, source, status, applied_date, notes)
SELECT c.candidate_id, 'Paytm', 'Python Developer', 'Internshala', 'Wishlist', NULL, NULL
FROM candidates c WHERE c.username = 'demo_aisha'
AND NOT EXISTS (SELECT 1 FROM tracked_jobs t WHERE t.candidate_id = c.candidate_id AND t.job_id IS NULL AND t.company = 'Paytm' AND t.role = 'Python Developer');
INSERT INTO tracked_jobs (candidate_id, company, role, source, status, applied_date, notes)
SELECT c.candidate_id, 'Atlassian', 'Junior Developer', 'LinkedIn', 'Interview', CURDATE() - INTERVAL 6 DAY, 'Online assessment done'
FROM candidates c WHERE c.username = 'demo_aisha'
AND NOT EXISTS (SELECT 1 FROM tracked_jobs t WHERE t.candidate_id = c.candidate_id AND t.job_id IS NULL AND t.company = 'Atlassian' AND t.role = 'Junior Developer');
INSERT INTO tracked_jobs (candidate_id, company, role, source, status, applied_date, notes)
SELECT c.candidate_id, 'TCS', 'Java Developer', 'Naukri', 'Applied', CURDATE() - INTERVAL 4 DAY, NULL
FROM candidates c WHERE c.username = 'demo_rahul'
AND NOT EXISTS (SELECT 1 FROM tracked_jobs t WHERE t.candidate_id = c.candidate_id AND t.job_id IS NULL AND t.company = 'TCS' AND t.role = 'Java Developer');
INSERT INTO tracked_jobs (candidate_id, company, role, source, status, applied_date, notes)
SELECT c.candidate_id, 'Wipro', 'Software Engineer', 'LinkedIn', 'Wishlist', NULL, 'Check referral options'
FROM candidates c WHERE c.username = 'demo_rahul'
AND NOT EXISTS (SELECT 1 FROM tracked_jobs t WHERE t.candidate_id = c.candidate_id AND t.job_id IS NULL AND t.company = 'Wipro' AND t.role = 'Software Engineer');
