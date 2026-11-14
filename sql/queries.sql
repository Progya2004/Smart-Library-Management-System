-- ============================================================================
-- SMART LIBRARY MANAGEMENT SYSTEM - SQL & DBMS IMPLEMENTATION FILE
-- Database: MySQL 8.0+ (InnoDB Engine)
-- Demonstrating: DDL, DML, Joins, Aggregates, Subqueries, Views, Triggers,
-- Stored Procedures, Transactions, and Constraints.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- SECTION 1: VIEWS
-- ----------------------------------------------------------------------------

-- View 1: Live Overdue Checkouts Monitor
DROP VIEW IF EXISTS v_overdue_issues;
CREATE VIEW v_overdue_issues AS
SELECT
    ir.id AS issue_id,
    u.first_name,
    u.last_name,
    u.email,
    sp.student_id,
    sp.department,
    b.title AS book_title,
    b.isbn,
    bc.copy_code,
    ir.issue_date,
    ir.due_date,
    DATEDIFF(CURDATE(), ir.due_date) AS days_overdue,
    (DATEDIFF(CURDATE(), ir.due_date) * 5.00) AS estimated_fine
FROM issue_records ir
INNER JOIN book_copies bc ON bc.id = ir.book_copy_id
INNER JOIN books b ON b.id = bc.book_id
INNER JOIN student_profiles sp ON sp.id = ir.student_id
INNER JOIN auth_user u ON u.id = sp.user_id
WHERE ir.status = 'issued'
  AND ir.due_date < CURDATE();

-- View 2: Book Catalog & Availability Summary
DROP VIEW IF EXISTS v_book_availability;
CREATE VIEW v_book_availability AS
SELECT
    b.id,
    b.isbn,
    b.title,
    a.name AS author_name,
    c.name AS category_name,
    p.name AS publisher_name,
    b.publication_year,
    b.total_copies,
    b.available_copies,
    (b.total_copies - b.available_copies) AS checked_out_copies,
    ROUND((b.available_copies / NULLIF(b.total_copies, 0)) * 100, 2) AS availability_percent
FROM books b
INNER JOIN authors a ON a.id = b.author_id
LEFT JOIN categories c ON c.id = b.category_id
LEFT JOIN publishers p ON p.id = b.publisher_id;

-- View 3: Student Library Activity & Liability Summary
DROP VIEW IF EXISTS v_student_summary;
CREATE VIEW v_student_summary AS
SELECT
    sp.id AS profile_id,
    sp.student_id,
    CONCAT(u.first_name, ' ', u.last_name) AS student_name,
    u.email,
    sp.department,
    sp.account_active,
    COUNT(DISTINCT CASE WHEN ir.status = 'issued' THEN ir.id END) AS active_loans,
    COUNT(DISTINCT CASE WHEN ir.status = 'returned' THEN ir.id END) AS completed_loans,
    COALESCE(SUM(CASE WHEN f.is_paid = 0 AND f.is_waived = 0 THEN f.amount END), 0.00) AS pending_fines,
    COALESCE(SUM(CASE WHEN f.is_paid = 1 THEN f.amount END), 0.00) AS total_fines_paid
FROM student_profiles sp
INNER JOIN auth_user u ON u.id = sp.user_id
LEFT JOIN issue_records ir ON ir.student_id = sp.id
LEFT JOIN fines f ON f.student_id = sp.id
GROUP BY sp.id, sp.student_id, u.first_name, u.last_name, u.email, sp.department, sp.account_active;


-- ----------------------------------------------------------------------------
-- SECTION 2: STORED PROCEDURES
-- ----------------------------------------------------------------------------

DELIMITER $$

-- Stored Procedure: Calculate Total Outstanding Fines for a Student
DROP PROCEDURE IF EXISTS sp_calculate_student_fines$$
CREATE PROCEDURE sp_calculate_student_fines(
    IN p_student_id VARCHAR(20),
    OUT p_total_pending DECIMAL(10,2)
)
BEGIN
    SELECT COALESCE(SUM(f.amount), 0.00)
    INTO p_total_pending
    FROM fines f
    INNER JOIN student_profiles sp ON sp.id = f.student_id
    WHERE sp.student_id = p_student_id
      AND f.is_paid = 0
      AND f.is_waived = 0;
END$$

-- Stored Procedure: Transactional Book Issue
DROP PROCEDURE IF EXISTS sp_issue_book_copy$$
CREATE PROCEDURE sp_issue_book_copy(
    IN p_copy_code VARCHAR(50),
    IN p_student_id VARCHAR(20),
    IN p_issued_by_user_id INT,
    IN p_due_days INT,
    OUT p_status_code INT -- 0: Success, 1: Copy Unavailable, 2: Student Exceeded Limit
)
proc_label: BEGIN
    DECLARE v_copy_id INT;
    DECLARE v_book_id INT;
    DECLARE v_is_available BOOLEAN;
    DECLARE v_student_pk INT;
    DECLARE v_active_loans INT;

    -- Verify copy availability
    SELECT id, book_id, is_available
    INTO v_copy_id, v_book_id, v_is_available
    FROM book_copies
    WHERE copy_code = p_copy_code;

    IF v_copy_id IS NULL OR v_is_available = 0 THEN
        SET p_status_code = 1;
        LEAVE proc_label;
    END IF;

    -- Verify student eligibility
    SELECT id INTO v_student_pk
    FROM student_profiles
    WHERE student_id = p_student_id AND account_active = 1;

    SELECT COUNT(*) INTO v_active_loans
    FROM issue_records
    WHERE student_id = v_student_pk AND status = 'issued';

    IF v_active_loans >= 3 THEN
        SET p_status_code = 2;
        LEAVE proc_label;
    END IF;

    -- Execute Atomic Issue
    START TRANSACTION;
        INSERT INTO issue_records (
            book_copy_id, student_id, issued_by_id,
            issue_date, due_date, status, remarks
        ) VALUES (
            v_copy_id, v_student_pk, p_issued_by_user_id,
            CURDATE(), DATE_ADD(CURDATE(), INTERVAL p_due_days DAY), 'issued', 'Processed via Stored Procedure'
        );

        UPDATE book_copies
        SET is_available = 0
        WHERE id = v_copy_id;

        UPDATE books
        SET available_copies = available_copies - 1
        WHERE id = v_book_id;
    COMMIT;

    SET p_status_code = 0;
END$$

DELIMITER ;


-- ----------------------------------------------------------------------------
-- SECTION 3: 16 COMPREHENSIVE PRACTICAL SQL QUERIES
-- ----------------------------------------------------------------------------

-- QUERY 1: SELECT with WHERE, LIKE, and OR (Catalogue Search by Keyword)
-- Searches titles, descriptions, and ISBN codes matching search terms
SELECT id, isbn, title, publication_year, available_copies
FROM books
WHERE title LIKE '%Python%'
   OR description LIKE '%data structures%'
   OR isbn LIKE '978%';

-- QUERY 2: BETWEEN and IN Operators
-- Filter books published between a range and within select categories
SELECT b.id, b.title, b.publication_year, c.name AS category
FROM books b
INNER JOIN categories c ON c.id = b.category_id
WHERE b.publication_year BETWEEN 2015 AND 2024
  AND c.name IN ('Computer Science', 'Information Technology', 'Mathematics');

-- QUERY 3: Multi-Table INNER JOIN (Active Circulation Registry)
-- Combines IssueRecord, BookCopy, Book, Author, StudentProfile, and Auth User
SELECT
    ir.id AS checkout_id,
    b.title AS book_title,
    a.name AS author_name,
    bc.copy_code,
    sp.student_id,
    CONCAT(u.first_name, ' ', u.last_name) AS student_name,
    ir.issue_date,
    ir.due_date
FROM issue_records ir
INNER JOIN book_copies bc ON bc.id = ir.book_copy_id
INNER JOIN books b ON b.id = bc.book_id
INNER JOIN authors a ON a.id = b.author_id
INNER JOIN student_profiles sp ON sp.id = ir.student_id
INNER JOIN auth_user u ON u.id = sp.user_id
WHERE ir.status = 'issued'
ORDER BY ir.due_date ASC;

-- QUERY 4: LEFT JOIN with Aggregate functions (Author Publication Count)
-- Authors who have books, as well as authors without books cataloged yet
SELECT
    a.id,
    a.name AS author_name,
    COUNT(b.id) AS total_books,
    COALESCE(SUM(b.total_copies), 0) AS total_physical_copies
FROM authors a
LEFT JOIN books b ON b.author_id = a.id
GROUP BY a.id, a.name
ORDER BY total_books DESC;

-- QUERY 5: RIGHT JOIN Demonstration (Categories vs Catalogued Books)
SELECT
    c.name AS category_name,
    COUNT(b.id) AS total_titles_in_category
FROM books b
RIGHT JOIN categories c ON c.id = b.category_id
GROUP BY c.id, c.name;

-- QUERY 6: GROUP BY with HAVING (Heavy Readers / Frequent Borrowers)
-- Identifies students who have borrowed 3 or more books historically
SELECT
    sp.student_id,
    CONCAT(u.first_name, ' ', u.last_name) AS student_name,
    sp.department,
    COUNT(ir.id) AS total_borrowings
FROM student_profiles sp
INNER JOIN auth_user u ON u.id = sp.user_id
INNER JOIN issue_records ir ON ir.student_id = sp.id
GROUP BY sp.id, sp.student_id, u.first_name, u.last_name, sp.department
HAVING COUNT(ir.id) >= 3
ORDER BY total_borrowings DESC;

-- QUERY 7: Aggregate Functions (AVG, MIN, MAX, SUM loan and fine metrics)
SELECT
    COUNT(*) AS total_fines_issued,
    SUM(amount) AS gross_fine_volume,
    ROUND(AVG(amount), 2) AS average_fine,
    MIN(amount) AS minimum_fine,
    MAX(amount) AS maximum_fine,
    ROUND(AVG(days_overdue), 1) AS average_days_late
FROM fines;

-- QUERY 8: Subquery in WHERE clause with NOT IN (Never Borrowed Titles)
-- Finds books in the library that have never had a single physical copy checked out
SELECT id, isbn, title
FROM books
WHERE id NOT IN (
    SELECT DISTINCT bc.book_id
    FROM issue_records ir
    INNER JOIN book_copies bc ON bc.id = ir.book_copy_id
);

-- QUERY 9: Correlated Subquery (Student with their Highest Outstanding Fine)
SELECT
    sp.student_id,
    CONCAT(u.first_name, ' ', u.last_name) AS student_name,
    (
        SELECT MAX(f.amount)
        FROM fines f
        WHERE f.student_id = sp.id
          AND f.is_paid = 0
          AND f.is_waived = 0
    ) AS highest_unpaid_fine
FROM student_profiles sp
INNER JOIN auth_user u ON u.id = sp.user_id
WHERE EXISTS (
    SELECT 1 FROM fines f
    WHERE f.student_id = sp.id AND f.is_paid = 0 AND f.is_waived = 0
);

-- QUERY 10: Derived Table / Subquery in FROM (Monthly Circulation Growth)
SELECT
    checkout_month,
    monthly_checkouts,
    ROUND((monthly_checkouts / NULLIF(total_year_checkouts, 0)) * 100, 2) AS percent_of_yearly_volume
FROM (
    SELECT
        DATE_FORMAT(issue_date, '%Y-%m') AS checkout_month,
        COUNT(*) AS monthly_checkouts,
        (SELECT COUNT(*) FROM issue_records WHERE YEAR(issue_date) = YEAR(CURDATE())) AS total_year_checkouts
    FROM issue_records
    WHERE YEAR(issue_date) = YEAR(CURDATE())
    GROUP BY DATE_FORMAT(issue_date, '%Y-%m')
) AS monthly_stats
ORDER BY checkout_month;

-- QUERY 11: Transaction Demonstration with ACID Compliance
START TRANSACTION;
    -- Step A: Mark issue record as returned
    UPDATE issue_records
    SET status = 'returned', return_date = CURDATE()
    WHERE id = 101 AND status = 'issued';

    -- Step B: Make physical copy available again
    UPDATE book_copies
    SET is_available = 1
    WHERE id = (SELECT book_copy_id FROM issue_records WHERE id = 101);

    -- Step C: Increment book's cached available copies
    UPDATE books
    SET available_copies = available_copies + 1
    WHERE id = (
        SELECT bc.book_id
        FROM book_copies bc
        INNER JOIN issue_records ir ON ir.book_copy_id = bc.id
        WHERE ir.id = 101
    );
COMMIT;

-- QUERY 12: Complex Report - Category Utilization Rate
SELECT
    c.name AS category_name,
    COUNT(DISTINCT b.id) AS total_titles,
    SUM(b.total_copies) AS total_physical_stock,
    SUM(b.total_copies - b.available_copies) AS currently_loaned,
    ROUND(
        (SUM(b.total_copies - b.available_copies) / NULLIF(SUM(b.total_copies), 0)) * 100,
        2
    ) AS utilization_rate_percentage
FROM categories c
INNER JOIN books b ON b.category_id = c.id
GROUP BY c.id, c.name
ORDER BY utilization_rate_percentage DESC;

-- QUERY 13: Overdue Books with Custom Dynamic Fine Projection
SELECT
    b.title AS book_title,
    bc.copy_code,
    sp.student_id,
    ir.due_date,
    DATEDIFF(CURDATE(), ir.due_date) AS overdue_days,
    CASE
        WHEN DATEDIFF(CURDATE(), ir.due_date) <= 7 THEN DATEDIFF(CURDATE(), ir.due_date) * 5.00
        WHEN DATEDIFF(CURDATE(), ir.due_date) <= 14 THEN (7 * 5.00) + ((DATEDIFF(CURDATE(), ir.due_date) - 7) * 10.00)
        ELSE (7 * 5.00) + (7 * 10.00) + ((DATEDIFF(CURDATE(), ir.due_date) - 14) * 20.00)
    END AS tiered_penalty_amount
FROM issue_records ir
INNER JOIN book_copies bc ON bc.id = ir.book_copy_id
INNER JOIN books b ON b.id = bc.book_id
INNER JOIN student_profiles sp ON sp.id = ir.student_id
WHERE ir.status = 'issued'
  AND ir.due_date < CURDATE()
ORDER BY overdue_days DESC;

-- QUERY 14: Top 5 Active Borrowers with Liability Snapshot
SELECT
    sp.student_id,
    CONCAT(u.first_name, ' ', u.last_name) AS student_name,
    sp.department,
    COUNT(ir.id) AS lifetime_borrow_count,
    COALESCE(SUM(CASE WHEN f.is_paid = 0 AND f.is_waived = 0 THEN f.amount END), 0.00) AS pending_debt
FROM student_profiles sp
INNER JOIN auth_user u ON u.id = sp.user_id
LEFT JOIN issue_records ir ON ir.student_id = sp.id
LEFT JOIN fines f ON f.student_id = sp.id
GROUP BY sp.id, sp.student_id, u.first_name, u.last_name, sp.department
ORDER BY lifetime_borrow_count DESC
LIMIT 5;

-- QUERY 15: High-Demand Books (Waitlist vs Available Inventory)
SELECT
    b.title,
    b.isbn,
    b.total_copies,
    b.available_copies,
    COUNT(r.id) AS active_reservations_in_queue
FROM books b
INNER JOIN reservations r ON r.book_id = b.id
WHERE r.status = 'active'
GROUP BY b.id, b.title, b.isbn, b.total_copies, b.available_copies
ORDER BY active_reservations_in_queue DESC;

-- QUERY 16: Fine Reconciliation Ledger (Total Assessed vs Total Paid per Student)
SELECT
    sp.student_id,
    CONCAT(u.first_name, ' ', u.last_name) AS student_name,
    COUNT(DISTINCT f.id) AS total_fines_count,
    SUM(f.amount) AS total_assessed,
    COALESCE(SUM(fp.amount_paid), 0.00) AS total_collected,
    (SUM(f.amount) - COALESCE(SUM(fp.amount_paid), 0.00)) AS net_discrepancy
FROM student_profiles sp
INNER JOIN auth_user u ON u.id = sp.user_id
INNER JOIN fines f ON f.student_id = sp.id
LEFT JOIN fine_payments fp ON fp.fine_id = f.id
WHERE f.is_waived = 0
GROUP BY sp.id, sp.student_id, u.first_name, u.last_name
ORDER BY net_discrepancy DESC;
