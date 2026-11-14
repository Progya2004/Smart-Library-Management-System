# Testing & Verification Guide: Smart Library Management System

This document outlines step-by-step test procedures for validating the core functional workflows and security rules of the Smart Library Management System.

---

## Prerequisites

1. MySQL running and database `library_db` created.
2. Migrations applied: `python manage.py migrate`
3. Fixture data loaded: `python manage.py loaddata fixtures/sample_data.json`
4. Server running: `python manage.py runserver`

---

## Test Scenario 1: Register and Log In as a Student

- **Objective:** Verify student self-registration and account generation.
- **Steps:**
  1. Navigate to `/accounts/register/`.
  2. Complete the form with First Name, Last Name, Username `student1`, Email `student1@example.com`, Student ID `STU2024001`, Department `Computer Science`, and Password `LibraryPass123!`.
  3. Submit the registration form.
  4. Verify redirect to `/accounts/login/` with a success message.
  5. Log in with `student1` and the password.
- **Expected Outcome:** User is redirected to `/dashboard/student/` showing "Welcome, student1" and personalized student cards.

---

## Test Scenario 2: Log In as an Administrator / Librarian

- **Objective:** Verify admin dashboard access and staff privileges.
- **Steps:**
  1. Create a superuser if not done: `python manage.py createsuperuser`.
  2. Log in using the admin account credentials.
- **Expected Outcome:** User is redirected to `/dashboard/admin/` displaying full KPIs, Chart.js visual charts, and management navigation (Authors, Publishers, Categories, Circulation, Fines).

---

## Test Scenario 3: Add and Update Books

- **Objective:** Verify Book, Author, Publisher, Category relations and copy generation.
- **Steps:**
  1. Log in as Librarian and go to `/books/add/`.
  2. Fill in:
     - ISBN: `9780134494166`
     - Title: `Clean Architecture`
     - Author: Select `Robert C. Martin`
     - Initial Copies: `2`
  3. Submit form.
  4. Navigate to the newly created book detail page.
  5. Click **Edit** and change publication year to `2017`.
- **Expected Outcome:** Book is saved with `total_copies = 2` and `available_copies = 2`. The inventory table lists barcodes `9780134494166-01` and `9780134494166-02`.

---

## Test Scenario 4: Issue an Available Book Copy

- **Objective:** Test transactional checkout.
- **Steps:**
  1. Go to `/circulation/issue/`.
  2. Input Student ID: `STU2024001`.
  3. Input Copy Barcode: `9780134494166-01`.
  4. Submit checkout.
- **Expected Outcome:**
  - `IssueRecord` created with status `issued`.
  - Copy `9780134494166-01` is marked `is_available = False`.
  - `Clean Architecture` available copies decrements from `2` to `1`.
  - In-app notification delivered to `student1`.

---

## Test Scenario 5: Attempt to Issue an Unavailable Book Copy

- **Objective:** Enforce zero-duplicate checkout integrity.
- **Steps:**
  1. Return to `/circulation/issue/`.
  2. Input Student ID `STU2024001` (or another student).
  3. Re-enter the same copy code: `9780134494166-01`.
  4. Attempt to submit.
- **Expected Outcome:** Form validation stops submission with error: *"This copy is currently checked out or unavailable."* No duplicate transaction can be generated.

---

## Test Scenario 6 & 7: Return a Book & Verify Inventory Restoration

- **Objective:** Verify return processing and atomic counter updates.
- **Steps:**
  1. Go to `/circulation/` and click **Return** on the active issue for `9780134494166-01`.
  2. Set Return Date to today, condition to `Good`.
  3. Submit return.
- **Expected Outcome:**
  - Issue status changes to `returned`.
  - Copy `9780134494166-01` availability restored to `True`.
  - `Clean Architecture` available copies increments from `1` back to `2`.

---

## Test Scenario 8: Calculate an Overdue Fine

- **Objective:** Automatic penalty assessment based on due date.
- **Steps:**
  1. Issue a copy to `STU2024001` with a retroactive due date (e.g. 5 days ago).
  2. Click **Return Book**.
  3. The return inspection screen displays: *"This book is currently 5 day(s) overdue. Fine: ₹25.00"*.
  4. Submit return.
- **Expected Outcome:**
  - Fine record is created for ₹25.00 with `days_overdue = 5` and `is_paid = False`.
  - Overdue notification sent to student.

---

## Test Scenario 9: Record a Fine Payment

- **Objective:** Financial payment receipting.
- **Steps:**
  1. Navigate to `/fines/`.
  2. Locate the unpaid ₹25.00 fine and click **Collect**.
  3. Enter Amount Collected: `25.00`, Payment Method: `UPI / QR`, Reference: `UPI-98234112`.
  4. Submit payment.
- **Expected Outcome:**
  - Fine status updates to `Paid`.
  - Payment is logged under payment receipts audit trail with timestamp and librarian username.
  - Student receives confirmation notification.

---

## Test Scenario 10: Reserve an Unavailable Book

- **Objective:** Waitlist queue for checked-out titles.
- **Steps:**
  1. Ensure all physical copies of a book are checked out (`available_copies == 0`).
  2. Log in as a student and view the book details.
  3. Click **Reserve This Book**.
- **Expected Outcome:**
  - Reservation created with `queue_position = 1` and hold expiry date set.
  - Confirmation alert displayed in student's dashboard.

---

## Test Scenario 11: Notify Next Student on Book Check-in

- **Objective:** Auto-trigger next-in-line notification upon return.
- **Steps:**
  1. While the book has an active reservation from Scenario 10, log in as librarian and process the return of that title's copy.
- **Expected Outcome:**
  - Atomic return logic detects active reservation.
  - Automatically dispatches `reservation_available` notification to the reserving student with collection notice.

---

## Test Scenario 12: Verify Role-Based Access Restrictions

- **Objective:** Ensure student users cannot access librarian endpoints.
- **Steps:**
  1. Log in as student `student1`.
  2. Try to manually navigate to:
     - `/dashboard/admin/`
     - `/circulation/issue/`
     - `/accounts/students/`
     - `/books/add/`
- **Expected Outcome:** Requests are rejected and redirected safely to login or student portal; student cannot modify catalog, issue records, or other students' private records.
