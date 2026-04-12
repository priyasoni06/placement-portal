# Placement Portal Application
This project is a placement portal that helps institutes manage student registrations, company recruitment drives, and applications.
This repository contains my daily progress and code for the Modern Application Development 1 project.

## 1. Project Overview
The Enterprise Placement Management System is a Flask-based web application that streamlines university placements. Students can apply to jobs, companies can manage hiring, and administrators can oversee the entire process through a structured system.

---

## 2. Technologies Used
- Flask (Core Backend Framework)
- SQLAlchemy (Object Relational Mapper)
- SQLite (Relational Database)
- Jinja2 (Dynamic HTML Templating)
- Bootstrap 5 (Responsive Frontend UI/UX)
- Chart.js (Real-time Visual Analytics)
- Flask-Login (Authentication and Session Management)

---

## 3. Running the Application
1. Ensure Python is installed on your system.

2. Install all required dependencies (Flask, Flask-SQLAlchemy, Flask-Login, Werkzeug).

3. Initialize the application and start the server using:
    python app.py

4. Open a web browser and navigate to:
    http://127.0.0.1:5000/homepage

5. Admin Login: (Use the admin credentials you registered, or register a new user and assign the admin role via the database).

---

## 4. User Roles and Key Functionalities

### Student
- Register and manage academic profiles.
- Browse active, approved placement drives (automatically hides blacklisted companies).
- Apply for drives and track progress via interactive Chart.js dashboards.
- Accept or decline final job offers.

### Company (HR)
- Register corporate profiles (requires Admin approval to become active).
- Post and manage placement drives with strict deadlines.
- Smart Hiring Pipeline: Utilize state-aware UI buttons to seamlessly move candidates through stage (Applied → Shortlisted → Interviewing → Offered).     
- Track candidate success and pipeline drop-offs via visual analytics.

### Administrator
- admin@example.com(to access the admin dashboard) and the password is "1234" choose you role as admin.
- Global oversight of the entire platform.
- Approve, reject, or blacklist Company accounts.
- Suspend or close active job drives.
- Monitor student data and revoke access (blacklist) if necessary.
- View global metrics and placement success rates.

---

## 5. API Endpoints

### Student APIs
- GET /api/students - Fetch all students
- GET /api/students/<id> - Fetch a specific student
- POST /api/students - Create a new student
- PUT /api/students/<id> - Update student details
- DELETE /api/students/<id> - Delete a student

### Company APIs
- GET /api/companies - Fetch all companies
- GET /api/companies/<id> - Fetch a specific company
- POST /api/companies - Create a new company
- PUT /api/companies/<id> - Update company details
- DELETE /api/companies/<id> - Delete a company

### Application APIs
- GET /api/applications - Fetch all applications
- GET /api/applications/<id> - Fetch a specific application
- POST /api/applications - Submit a new application
- PUT /api/applications/<id> - Update application pipeline status
- DELETE /api/applications/<id> - Delete an application

---

## 6. Project Structure
- app.py – Application entry point and configuration
- models.py – Database schema and SQLAlchemy relationships
- controllers.py – Core backend logic, routing, and APIs
- templates/ – Jinja2-based dynamic HTML templates
- static/ – CSS, JavaScript, and user uploads (Resumes)

---

## 7. Errors Encountered and Solutions

### 1. In Student Dashboard Students were able to see and apply to job drives posted by companies that the Admin had already blacklisted.
- Resolved by updating the SQLAlchemy queries to enforce a strict join and filter out drives where the company status was 'BLACKLISTED'.

### 2. State-Machine UI Buttons Disappearing
The HR "Take Action" buttons (Shortlist, Interview, Offer) completely disappeared on the student details page.
This occurred because the Jinja template was checking for app_status, but the controller wasn't passing the variable. Resolved by extracting the application status in controllers.py and passing it to render_template.

### 3. Chart.js Dropping Placed Candidates
Students who "Accepted" an offer or "Declined" it disappeared from the Company Analytics charts entirely.
This happened because the Jinja math was looking strictly for the word "OFFERED". Resolved by updating the Jinja selectattr logic to use the in filter (e.g., ["OFFERED", "ACCEPTED"]).

### 4. Template Crashing with Undefined 'now'
The application history table crashed with a now is undefined error when trying to check if a drive deadline had passed.
Resolved by importing datetime in the controller and explicitly passing now=datetime.now() to the template context.

### 5. Cross-Role Navigation Logging Users Out
Admins reviewing student profiles were getting kicked to the homepage when clicking the hardcoded "Back" button.
Resolved by replacing hardcoded URLs with an inline JavaScript trick (onclick="history.back(); return false;") to safely preserve session context and role filters.

### 6. Missing Placement Table Data
The database Placement table was empty even after students accepted job offers, which violated a core rubric requirement.
Resolved by writing backend logic to silently generate a Placement record (pulling the salary from the Job table) the moment a student clicks "Accept Offer".

### 7. Duplicate Applications
Students were able to apply multiple times to the same placement drive.
Resolved by adding a composite unique constraint on (student_id, job_id) in the Application database model.

### 8. Jinja Logical OR Syntax Errors
Writing {% if status == 'OFFERED' or 'ACCEPTED' %} in the template caused the condition to always evaluate to True.
Resolved by correcting the syntax to standard Python list inclusion: {% if status in ['OFFERED', 'ACCEPTED'] %}.

### 9. File Upload Path Errors
Uploaded student resumes were saving in the wrong directory and returning 404 Not Found errors when clicked.
Resolved by using Werkzeug's secure_filename and properly configuring the UPLOAD_FOLDER path in the Flask app configuration.

### 10. Circular Import Errors
The application failed to start due to circular imports between app.py, models.py, and controllers.py.
Resolved by restructuring the database initialization (db.init_app(app)) and moving route imports to the bottom of the main file.

### 11. Responsive Grid Squishing UI Cards
Wrapping profile cards in an 8-column Bootstrap grid caused the inner content to squish awkwardly on smaller screens.
Resolved by using Bootstrap's d-flex flex-column h-100 and flex-grow-1 classes to ensure equal-height, responsive cards.

### 12. Password Storage Vulnerability
Initially, user passwords were saved as plain text in the database.
Resolved by importing generate_password_hash and check_password_hash from werkzeug.security to encrypt all passwords before storing them.

### 13. Unauthorized Route Access
Companies could access the Admin dashboard by simply typing /admin/dashboard into the URL bar.
Resolved by adding @login_required and custom role-checking logic at the very top of every restricted controller function.

### 14. Missing Flash Messages
Success and error notifications weren't showing up after form submissions.
Resolved by adding the get_flashed_messages() loop into the base HTML template so alerts display across all pages.

### 15. Dynamic Links Failing in Loops
In the Company Dashboard, clicking on an applicant's profile didn't load the right student because the link lacked an ID.
Resolved by dynamically generating URLs in Jinja using href="/company/student_profile/{{ app.student.id }}".

### 16. Database Column Addition Crashes
Adding new attributes (like cgpa) to the Student model after the database was created caused "no such column" errors.
Resolved by deleting the old sqlite3 file and letting SQLAlchemy recreate the database with the updated schema.

### 17. Timezone Discrepancies
Drives were showing as "Ended" a day early because the server time didn't match local time.
Resolved by standardizing datetime.now(timezone.utc) for all database timestamps.

### 18. Empty Table Display Errors
Viewing a student with zero applications caused the UI table to look broken and empty.
Resolved by adding an {% if not applications %} block in Jinja to display a friendly "No applications found" placeholder message.

### 19. Foreign Key Integrity Errors
Deleting a job drive caused database crashes because applications were still linked to it.
Resolved by configuring SQLAlchemy cascade rules (cascade="all, delete") to automatically remove linked applications when a drive is deleted.

### 20. Chart.js Canvas Resizing Glitches
The analytics charts would continuously grow in size or overflow the screen when the browser window was resized.
Resolved by placing the <canvas> tag inside a relative wrapper <div> and setting Chart.js options to maintainAspectRatio: false.

### 21. Navbar Active State Missing
Users couldn't tell which page they were currently on because the navigation bar didn't highlight the active tab.
Resolved by passing an active_page variable from the controller to the template to dynamically assign the Bootstrap active class.

### 22. Unhandled Exception on Form Submit
If a user tried to register with an email that already existed, the application threw an unhandled 500 Internal Server Error.
Resolved by wrapping the database commit in a try/except IntegrityError block and flashing a user-friendly error message.

### 23. Student Status Not Updating Globally
When a student accepted a job, the application status updated, but their main profile didn't show as "Placed."
Resolved by updating the student.is_placed = True boolean simultaneously with the application status during the accept_offer route.

### 24. Missing CSRF Protection on Custom Forms
Manual HTML forms were failing security checks or submitting empty data unexpectedly.
Resolved by ensuring proper form structures and relying on secure request.form.get() methods in the backend.

### 25. PDF Resumes Displaying as Gibberish
Clicking "View Resume" downloaded the file instead of opening it, or sometimes displayed raw binary text.
Resolved by ensuring the uploaded files retained their .pdf extension and opening the link with target="_blank" for native browser PDF viewing.

### 26. Input Validation Errors
Invalid inputs such as incorrect phone numbers and CGPA values were accepted.  
Resolved by implementing validation checks before storing data.

---

### VIDEO Representaion:
https://drive.google.com/file/d/1zCtxFQN4gKE4Ra_y364PBcn-USKWFwLr/view?usp=sharing


