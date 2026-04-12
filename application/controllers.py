from flask import Flask, request, render_template, flash, redirect, url_for, jsonify
from flask import current_app as app
from .models import *
# --------- Security ---------
from flask_login import login_required, current_user, login_user, logout_user
from werkzeug.utils import secure_filename 
from werkzeug.security import generate_password_hash, check_password_hash
from application.functions import *

import random # Used in API mock data generation
import os # Used for secure file operations
from sqlalchemy import or_

app.config["SECRET_KEY"] = "8f42a7305491794b8b5f74c456b8500a"

# --- Global Security Middleware ---
@app.before_request
def enforce_blacklist():
    # Only check users who are currently logged in
    if current_user.is_authenticated:
        
        # 1. Restrict Blacklisted Companies
        if current_user.role == 'company' and current_user.company_profile.status == 'BLACKLISTED':
            logout_user() # Invalidate session
            flash("Your company account has been Blacklisted by the Admin.", "danger")
            return redirect("/login")
            
        # 2. Restrict Blacklisted Students
        if current_user.role == 'student' and current_user.student_profile.status == 'BLACKLISTED':
            logout_user() # Invalidate session
            flash("Your account has been Blacklisted. Please contact Admin.", "danger")
            return redirect("/login")

@app.route("/homepage")
def homepage():
    return render_template("index.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method== "POST":
        email= request.form["email"]
        pwd= request.form.get("pwd")
        this_user= User.query.filter_by(email= email).first()
        if this_user:
            if check_password_hash(this_user.password, pwd): # Verify password hash
                # --- Initialize Session ---
                login_user(this_user) 
                if this_user.role == "admin":
                    return redirect(url_for("admin_dash"))
                if this_user.role == "student":
                    if this_user.student_profile.status == 'BLACKLISTED':
                        logout_user() 
                        flash("Your account has been Blacklisted. Please contact Admin.", "danger")
                        return redirect(url_for("login"))
                    return redirect(url_for("stud_dash"))
                if this_user.role == "company":
                    if this_user.company_profile.status=="PENDING":
                        flash("Awaiting admin approval", "warning")
                        return redirect(url_for("login"))
                    if this_user.company_profile.status=="REJECTED":
                        flash("your request has been Rejected. Please contact the admin.", "danger")
                        return redirect(url_for("homepage"))
                    if this_user.company_profile.status=="BLACKLISTED":
                        flash("your request has been Blacklisted. Please contact the admin.", "danger")
                        return redirect(url_for("homepage"))
                    return redirect(url_for("comp_dash"))
                else:
                    flash("Invalid login", "danger")
                    return redirect(url_for("homepage"))
            else:
                flash("Invalid password", "danger")
                return redirect(url_for("login"))
        else:
            flash("Account not found!, Please register account first", "danger")
            return redirect(url_for("homepage"))
    return render_template("login.html")

@app.route("/register_student", methods= ["GET", "POST"])
def stud_register():
    if request.method== "POST":
        roll_no = request.form.get("roll_no")
        username= request.form["username"]
        email= request.form["email"]
        pwd= request.form.get("pwd")
        branch= request.form["branch"]
        cgpa= request.form["cgpa"]
        sem= request.form["sem"]
        phone= request.form["phone"]
        resume= request.files.get("resume")


        if not email or not pwd:
            flash("Email and Password are required!", "error")
            return redirect("/register_student")
        this_user= User.query.filter_by(email=email).first()
        if this_user:
            flash("This account already exists!, Please login", "info")
            return redirect("/login")
        else:
            # --- Resume Upload Handling ---
            if resume and resume.filename:
                filename= secure_filename(resume.filename)
                upload_path = os.path.join("static/uploads/resume", filename)
                resume.save(upload_path)
            else:
                upload_path = None
            hashed_pwd = generate_password_hash(pwd)

            new_user= User(email=email, password=hashed_pwd, role="student")
            new_student= Student(full_name=username, branch=branch, cgpa=cgpa, Semester=sem, Phone=phone, resume=upload_path, user= new_user, roll_no=roll_no)
            db.session.add(new_student)
            db.session.commit()
            flash("This account has been created, successfully!", "success")
            return redirect("/login")
    return render_template("register_student.html")

@app.route("/register_company", methods= ["GET", "POST"])
def comp_register():
    if request.method== "POST":
        company_name = request.form["company_name"]
        email= request.form["email"]
        pwd= request.form.get("pwd")
        url= request.form["url"]
        hr_name = request.form["hr_name"]
        location = request.form.get("location")
        industry = request.form.get("industry")
        contact= request.form["contact"]
        info= request.form["info"]
        this_user= User.query.filter_by(email=email).first()
        if this_user:
            flash("This email is already registered!", "danger")
            return redirect("/login")
        
        if Company.query.filter_by(company_name=company_name).first():
           flash("Company already registered. Contact Admin.", "warning")
           return redirect("/register_company")
        else:
            hashed_pwd = generate_password_hash(pwd)
            new_user= User(email=email, password=hashed_pwd, role='company') 
            new_company= Company(company_name=company_name, website=url, hr_contact=contact, location=location, industry=industry, about_company= info, user= new_user, hr_name = hr_name)
            db.session.add(new_company)
            db.session.commit()
            flash("Registration successful! Please wait for Admin approval.", "success")
            return redirect(url_for("homepage"))
    return render_template("register_company.html")

@app.route("/logout")
@no_cache
def logout():
    logout_user()
    flash("you have been logged out", "info")
    return redirect("/homepage")


@app.route("/admin/dashboard")
@login_required
@role_required('admin')
@no_cache
def admin_dash():
    # Retrieve admin profile from current session
    admin= current_user.admin_profile
   
    
    # --- Dashboard Metrics ---
    total_students = Student.query.filter_by(status="ACTIVE").count()
    total_companies= Company.query.filter_by(is_active=True).count()

    active_jobs = Job.query.filter(Job.status == 'APPROVED', Job.last_date >= datetime.now()).count() 

    total_apps= Application.query.count()

    pending_comp = Company.query.filter_by(status='PENDING').count()
    pending_jobs = Job.query.filter_by(status='PENDING').count()


    # Table Data Variables
    comp_req= Company.query.filter_by(status="PENDING").all()
    job_req= Job.query.filter_by(status="PENDING").all()
    return render_template(
        "admin_dash.html", 
        admin=admin, 
        
        # Aggregate Counts
        total_students=total_students,
        total_companies=total_companies,
        active_jobs=active_jobs,
        total_apps=total_apps,

        # Pending Approvals
        pending_comp=pending_comp,
        pending_jobs=pending_jobs,

        # Recent Requests
        comp_req=comp_req,
        job_req=job_req,
        active_page = 'admin_dash'
    )


@app.route("/admin/companies")
@login_required
@role_required('admin')
@no_cache
def admin_companies():
    search_query = request.args.get('search', '')
    status = request.args.get('status','')
    joined_after = request.args.get('joined_after', '')

    industry = request.args.get('industry', '')
    location = request.args.get('location', '')
    
    query = Company.query
    if status:
        query = query.filter(Company.status == status)

    if industry:
        query = query.filter(Company.industry.ilike(f'%{industry}%'))
    if location:
        query = query.filter(Company.industry.ilike(f'%{location}%'))

    if joined_after: 
        try: 
            # Parse string to datetime object
            date_obj = datetime.strptime(joined_after, '%Y-%m-%d')
            query = query.filter(Company.created_at >= date_obj)
        except ValueError:
            pass # TODO: Implement error handling for invalid date formats
    if search_query:
        query = query.join(User).filter(
            db.or_(
                Company.company_name.ilike(f'%{search_query}%'),
                User.email.ilike(f'%{search_query}%'),
                Company.industry.ilike(f'%{search_query}%'),
                Company.location.ilike(f'%{search_query}%'),
                db.cast(Company.created_at, db.String).ilike(f'%{search_query}%')
            )
        )

    companies = query.order_by(Company.created_at.desc()).all()

    return render_template("admin_companies.html",
                           companies=companies,
                           current_search=search_query,
                           current_status=status,
                           current_industry=industry,
                           current_location=location,
                           active_page = 'manage_companies')

@app.route("/admin/company_details/<int:company_id>")
@login_required
@role_required('admin')
def admin_view_company(company_id):
    company = Company.query.get_or_404(company_id)
    return render_template("as_company_details.html", company=company)

@app.route("/approve/company/<int:company_id>")
@login_required
@role_required('admin')
def approve_comp(company_id):
    company = Company.query.get_or_404(company_id)
    company.status = 'APPROVED'
    db.session.commit()
    flash(f"{company.company_name} has been approved!", 'success')
    return redirect(request.referrer or "/admin/companies")

@app.route("/reject/company/<int:company_id>")
@login_required
@role_required('admin')
def reject_comp(company_id):
    company = Company.query.get_or_404(company_id)
    company.status = 'REJECTED'
    db.session.commit()
    flash(f"{company.company_name} has been rejected!", 'danger')
    return redirect(request.referrer or "/admin/companies")

@app.route("/admin/blacklist_company/<int:company_id>")
@login_required
@role_required('admin')
def blacklist_company(company_id):
    company = Company.query.get_or_404(company_id)
    
    company.status = 'BLACKLISTED'
    db.session.commit()
    
    flash(f"{company.company_name} has been officially blacklisted.", "danger")
    return redirect("/admin/companies")


@app.route("/approve/drive/<int:drive_id>")
@login_required
@role_required('admin')
def approve_drive(drive_id):
    drive = Job.query.get_or_404(drive_id) 
    drive.status = 'APPROVED'
    db.session.commit()
    flash(f"{drive.job_title} job posting from {drive.company.company_name} has been approved!", 'success')
    return redirect(request.referrer or "/admin/dashboard")

@app.route("/reject/drive/<int:drive_id>")
@login_required
@role_required('admin')
def reject_drive(drive_id):
    drive = Job.query.get_or_404(drive_id) 
    drive.status = 'REJECTED'
    db.session.commit()
    flash(f"{drive.job_title} job posting from {drive.company.company_name} has been rejected!", 'danger')
    return redirect(request.referrer or "/admin/dashboard")

@app.route("/admin/drive_details/<int:drive_id>")
@login_required
@role_required('admin')
@no_cache
def admin_drive_details(drive_id):
    drive = Job.query.get_or_404(drive_id)
    
    return render_template("company_drive_details.html", now=datetime.now(),drive=drive, back_url='/admin/manage_drives')

@app.route("/admin/students")
@login_required
@role_required('admin')
@no_cache
def admin_students():
    search_query = request.args.get('search', '')
    dept_filter = request.args.get('dept', '')
    account_status = request.args.get('status', '')
    min_cgpa = request.args.get('min_cgpa', type=float)

    query = Student.query

    if dept_filter:
        query = query.filter(Student.branch == dept_filter)
    if account_status:
        query = query.filter(Student.status == account_status)
    if min_cgpa:    
        query = query.filter(Student.cgpa >= min_cgpa)
    if search_query:
        query = query.join(User).filter(
            db.or_(
                Student.full_name.ilike(f'%{search_query}%'),
                User.email.ilike(f'%{search_query}%'),
                Student.branch.ilike(f'%{search_query}%')
            )
        )
    students = query.order_by(Student.created_at.desc()).all()
    return render_template("admin_students.html",
                            students=students,
                            current_search = search_query,
                            current_status = account_status,
                            current_cgpa = min_cgpa,
                            current_dept = dept_filter,
                            active_page = 'manage_students'
                            )

@app.route("/admin/student_profile/<int:student_id>")
@login_required
@role_required('admin')
def admin_view_student(student_id):
    student = Student.query.get_or_404(student_id)

    # Fetch application history for the student
    # Join with Job and Company models to access related status fields
    applications = Application.query.filter_by(student_id=student.id).join(Job).order_by(Application.date_applied.desc()).all()
    return render_template("student_details.html", 
                           student=student,
                           applications=applications,
                           now=datetime.now())

@app.route("/admin/blacklist_student/<int:student_id>")
@login_required
@role_required('admin')
def blacklist_student(student_id):
    student = Student.query.get_or_404(student_id)
    
    student.status = 'BLACKLISTED'
    db.session.commit()
    
    flash(f"{student.full_name} has been blacklisted.", "danger")
    return redirect("/admin/students")

@app.route("/admin/reactivate_student/<int:student_id>")
@login_required
@role_required('admin')
def reactivate_student(student_id):
    student = Student.query.get_or_404(student_id)
    
    student.status = 'ACTIVE'
    db.session.commit()
    
    flash(f"{student.full_name} has been Reactivated.", "success")
    return redirect("/admin/students")

@app.route("/admin/manage_drives")
@login_required
@role_required('admin')
@no_cache
def manage_drives():
    search_query = request.args.get('q', '')
    status_filter = request.args.get('status', '')
    
    # Display only approved, closed, suspended, or rejected drives
    # Exclude drives associated with blacklisted companies
    query = Job.query.join(Company).filter(
        Job.status.in_(['APPROVED', 'CLOSED', 'SUSPENDED', 'REJECTED']),
        Company.status != 'BLACKLISTED'
    )
    
    if status_filter:
        query = query.filter(Job.status == status_filter)
        
    if search_query:
        query = query.join(Company).filter(
            db.or_(
                Job.job_title.ilike(f'%{search_query}%'),
                Company.company_name.ilike(f'%{search_query}%')
            )
        )
        
    drives = query.order_by(Job.created_at.desc()).all()
    current_time = datetime.now() # Use local time for deadline comparisons
    
    return render_template("admin_manage_drives.html", 
                           drives=drives, 
                           now=current_time, 
                           current_status=status_filter,
                           current_search=search_query,
                           active_page='manage_drives')

@app.route("/admin/drive_analytics/<int:drive_id>")
@login_required
@role_required('admin')
def drive_analytics(drive_id):
    drive = Job.query.get_or_404(drive_id)
    # Fetch all applications for this specific drive
    applications = Application.query.filter_by(job_id=drive_id).order_by(Application.date_applied.desc()).all()
    
    return render_template("admin_drive_analytics.html", drive=drive, applications=applications)

@app.route("/admin/suspend_drive/<int:drive_id>")
@login_required
@role_required('admin')
def suspend_drive(drive_id):
    drive = Job.query.get_or_404(drive_id)
    drive.status = 'SUSPENDED' 
    db.session.commit()
    flash(f"Drive '{drive.job_title}' has been suspended.", "warning")
    return redirect("/admin/manage_drives")

@app.route("/admin/resume_drive/<int:drive_id>")
@login_required
@role_required('admin')
def resume_drive(drive_id):
    drive = Job.query.get_or_404(drive_id)
    drive.status = 'APPROVED' 
    db.session.commit()
    flash(f"Drive '{drive.job_title}' has been resumed and is active.", "success")
    return redirect("/admin/manage_drives")

##--------CHARTS AND SUMMARIES----------->>
@app.route("/admin/summaries")
@login_required
@role_required('admin')
def admin_summaries():
    # --- 1. Pipeline Analytics (FIXED LOGIC) ---
    # Only count jobs that are actually live or successfully completed
    valid_job_statuses = ['APPROVED', 'CLOSED']
    
    total_postings = Job.query.join(Company).filter(
        Job.status.in_(valid_job_statuses),
        Company.status != 'BLACKLISTED'
    ).count()
    
    total_applications = Application.query.join(Job).join(Company).filter(
        Job.status.in_(valid_job_statuses),
        Company.status != 'BLACKLISTED'
    ).count()
    
    total_placements = Application.query.join(Job).join(Company).filter(
        Application.status.in_(['OFFERED', 'ACCEPTED']), # Both count as a placement!
        Job.status.in_(valid_job_statuses),
        Company.status != 'BLACKLISTED'
    ).count()

    # --- 2. Student Placement Data ---
    placed_students = Student.query.filter_by(is_placed=True).count()
    unplaced_students = Student.query.filter_by(is_placed=False).count()

    # --- 3. Company Status Data (ADDED REJECTED) ---
    comp_approved = Company.query.filter_by(status='APPROVED').count()
    comp_pending = Company.query.filter_by(status='PENDING').count()
    comp_blacklisted = Company.query.filter_by(status='BLACKLISTED').count()
    comp_rejected = Company.query.filter_by(status='REJECTED').count() # <-- NEW

    # --- 4. Drive Status Data ---
    drive_active = Job.query.join(Company).filter(Job.status == 'APPROVED', Company.status != 'BLACKLISTED').count()
    drive_pending = Job.query.join(Company).filter(Job.status == 'PENDING', Company.status != 'BLACKLISTED').count()
    drive_closed = Job.query.join(Company).filter(Job.status.in_(['CLOSED', 'SUSPENDED', 'REJECTED']), Company.status != 'BLACKLISTED').count()
    drive_canceled = Job.query.join(Company).filter(Company.status == 'BLACKLISTED').count()

    return render_template(
        "admin_summaries.html",
        total_postings=total_postings,
        total_applications=total_applications,
        total_placements=total_placements,
        
        placed_students=placed_students,
        unplaced_students=unplaced_students,
        
        comp_approved=comp_approved,
        comp_pending=comp_pending,
        comp_blacklisted=comp_blacklisted,
        comp_rejected=comp_rejected, # <-- NEW
        
        drive_active=drive_active,
        drive_pending=drive_pending,
        drive_closed=drive_closed,
        drive_canceled=drive_canceled,
        
        active_page='admin_summaries'
    )

## <-----------------------------Student dash------------------------------------------------------------------>

@app.route("/student/dashboard")
@login_required
@role_required('student')
def stud_dash():
    if current_user.student_profile.status != 'ACTIVE':
        logout_user()
        flash("Account Deactivated, Please contact the admin", "danger")
        return redirect("/homepage")
    
    if not current_user.student_profile.status:
        flash("Account Deactivated, Please contact the admin", "danger")
        return redirect("/homepage")
        
    # --- Dashboard Statistics ---
    student = current_user.student_profile
    applied_count = Application.query.filter_by(student_id=student.id).count()
    total_drives = Job.query.filter_by(status='APPROVED').count() 

    # --- Application Status Checks ---
    offers = Application.query.filter_by(student_id=student.id, status='OFFERED').all() 
    shortlisted_apps = Application.query.filter(
        Application.student_id == student.id,
        Application.status.in_(['SHORTLISTED', 'INTERVIEW'])
    ).all()
    current_time = datetime.now()
    # Fetch latest active drives
    latest_jobs = Job.query.filter(Job.status == 'APPROVED', Job.last_date >= current_time).order_by(Job.created_at.desc()).limit(2).all() 
    return render_template("student_dash.html", 
                           student=student, 
                           applied_count=applied_count, 
                           total_drives=total_drives, 
                           latest_jobs=latest_jobs,
                           offers=offers,
                           shortlisted_apps=shortlisted_apps, 
                           active_page='dashboard')

@app.route("/student/company/<int:company_id>")
@login_required
@role_required('student')  
def student_view_company(company_id):
    company = Company.query.get_or_404(company_id)
    
    return render_template("student_company_details.html", 
                           company=company, 
                           now=datetime.now(),
                           active_page='drives')

@app.route("/student/drives")
@login_required
@role_required('student')
def drives():
    student = current_user.student_profile
    
    search_query = request.args.get('search', '')
    status_filter = request.args.get('status', 'ALL')

    query = Job.query.join(Company)

    # Exclude postings from blacklisted companies
    query = query.filter(Company.status != 'BLACKLISTED')

    current_time = datetime.now()

    if status_filter == 'ACTIVE':
        query = query.filter(Job.status == "APPROVED", Job.last_date >= current_time)
    elif status_filter == 'SUSPENDED':
        query = query.filter(
                Job.status == 'SUSPENDED'
)
        
    elif status_filter == "ENDED":
        # Filter for drives that are manually closed or past their deadline
        query = query.filter(
                db.and_(Job.status == 'APPROVED', Job.last_date < current_time)
        )
    else:
        query = query.filter(Job.status.in_(['APPROVED', 'CLOSED', 'SUSPENDED']))

    if search_query:
        query = query.filter(
            db.or_(
                Job.job_title.ilike(f'%{search_query}%'),
                Company.company_name.ilike(f'%{search_query}%')
            )
        )
        
    filtered_jobs = query.order_by(Job.created_at.desc()).all()
    applied_job_ids = [app.job_id for app in Application.query.filter_by(student_id=student.id).all()]
    
    return render_template('student_drives.html',
                           student = student,
                           jobs=filtered_jobs,
                           applied_job_ids=applied_job_ids,
                           current_search=search_query,
                           current_status=status_filter,
                           now=current_time, 
                           active_page='drives')

# --- STUDENT VIEW DRIVE DETAILS ---
@app.route("/student/drive_details/<int:job_id>")
@login_required
@role_required('student')
def stud_drive_details(job_id):
    drive = Job.query.get_or_404(job_id)
    student = current_user.student_profile

    # Check for existing application
    existing_application = Application.query.filter_by(job_id=drive.id, student_id=student.id).first()

    return render_template("student_drive_details.html", 
                           drive=drive, 
                           application=existing_application,
                           now=datetime.now(),
                           active_page='drives')

@app.route("/student/apply/<int:job_id>", methods=["POST"])
@login_required
@role_required('student')
def apply_drive(job_id):
    drive = Job.query.get_or_404(job_id)
    student = current_user.student_profile
    
    current_time = datetime.now()
    # Backend validation: check drive status and deadline
    if drive.status != 'APPROVED' or (drive.last_date and drive.last_date < current_time):
        flash("This drive is no longer accepting applications.", "danger")
        return redirect(f"/student/drive_details/{job_id}")
        
    # Prevent duplicate applications
    existing_application = Application.query.filter_by(job_id=drive.id, student_id=student.id).first()
    if existing_application:
        flash("You have already applied for this position.", "warning")
        return redirect(f"/student/drive_details/{job_id}")
        
    new_app = Application(job_id=drive.id, student_id=student.id)
    db.session.add(new_app)
    db.session.commit()
    
    flash(f"Successfully applied to {drive.job_title} at {drive.company.company_name}!", "success")
    return redirect(f"/student/drive_details/{job_id}")

@app.route("/student/accept_offer/<int:app_id>", methods=["POST"])
@login_required
@role_required('student')
def accept_offer(app_id):
    app = Application.query.get_or_404(app_id)
    student = current_user.student_profile
    # Ensure they own this application
    if app.student_id != current_user.student_profile.id:
        flash("Unauthorized action.", "danger")
        return redirect("/student/dashboard")
        
    app.status = 'ACCEPTED' 
    student.is_placed = True # Update global student placement status

    # 2. Generate Placement Record
    # Verify placement doesn't already exist to prevent duplicates
    existing_placement = Placement.query.filter_by(application_id=app.id).first()

    if not existing_placement:
        new_placement = Placement(
            application_id=app.id,
            package=app.job.salary, # Retrieve salary directly from the associated job
            placed_on=datetime.now(timezone.utc) # Record the exact timestamp of placement
        )
        db.session.add(new_placement)

    # 3. Save to database
    flash("Congratulations! You have accepted the offer.", "success")
    db.session.commit()
    return redirect(f"/student/drive_details/{app.job_id}")
    

@app.route("/student/decline_offer/<int:app_id>", methods=["POST"])
@login_required
@role_required('student')   
def decline_offer(app_id):
    app = Application.query.get_or_404(app_id)
    if app.student_id != current_user.student_profile.id:
        return redirect("/student/dashboard")
        
    app.status = 'DECLINED'
    db.session.commit()
    
    flash("You have declined the offer.", "info")
    return redirect(f"/student/drive_details/{app.job_id}")

@app.route("/student/applications")
@login_required
@role_required('student')
def stud_applications():
    student = current_user.student_profile
    search_query = request.args.get('search', '')
    status_filter = request.args.get('status', '')
    drive_status_filter = request.args.get('drive_status', '')

    query = Application.query.join(Job).join(Company).filter(Application.student_id == student.id)

    if status_filter:
        if status_filter == 'OFFERED':
            # Include all offer-related states when filtering by 'OFFERED'
            query = query.filter(Application.status.in_(['OFFERED', 'ACCEPTED', 'DECLINED']))
        else:
            query = query.filter(Application.status == status_filter)

    # Apply drive status filters dynamically
    if drive_status_filter:
        current_time = datetime.now()
        
        if drive_status_filter == 'APPROVED':
            # Filter for active drives
            query = query.filter(Job.status == 'APPROVED', Company.status != 'BLACKLISTED', db.or_(Job.last_date == None, Job.last_date >= current_time))
            
        elif drive_status_filter == 'SUSPENDED':
            # Filter for suspended drives
            query = query.filter(Job.status == 'SUSPENDED', Company.status != 'BLACKLISTED')
            
        elif drive_status_filter == 'CLOSED':
            # Filter for closed or expired drives
            query = query.filter(Company.status != 'BLACKLISTED', db.or_(Job.status == 'CLOSED', db.and_(Job.status == 'APPROVED', Job.last_date != None, Job.last_date < current_time)))
            
        elif drive_status_filter == 'BLACKLISTED':
            # Filter for canceled drives (blacklisted company)
            query = query.filter(Company.status == 'BLACKLISTED')

    if search_query:
        query = query.filter(
            db.or_(
                Job.job_title.ilike(f'%{search_query}%'),
                Company.company_name.ilike(f'%{search_query}%')
            )
        )

    applications = query.order_by(Application.date_applied.desc()).all()

    total_applied = Application.query.filter_by(student_id=student.id).count()
    count_shortlisted = Application.query.filter_by(student_id=student.id, status='SHORTLISTED').count()
    count_interview = Application.query.filter_by(student_id=student.id, status='INTERVIEW').count()
    count_offers = Application.query.filter(
        Application.student_id == student.id, 
        Application.status.in_(['OFFERED', 'ACCEPTED'])
    ).count()
    count_rejected = Application.query.filter_by(student_id=student.id, status='REJECTED').count()

    return render_template("student_application.html",
                           applications=applications,
                           current_search=search_query,
                           current_status=status_filter,
                           total_applied=total_applied,
                           count_shortlisted=count_shortlisted,
                           count_interview=count_interview,
                           count_offers=count_offers,
                           count_rejected=count_rejected,
                           now=datetime.now(),
                           current_drive_status = drive_status_filter,
                           active_page='applications')


@app.route("/student/edit_profile", methods=["GET", "POST"])
@login_required
@role_required('student')
def edit_profile():
    student = current_user.student_profile

    if request.method == 'POST':
        try:
            # Form fields mapping to model attributes
            student.Phone = request.form.get('phone')
            student.cgpa = float(request.form.get('cgpa'))
            student.Semester = int(request.form.get("sem"))
            
            resume = request.files.get("resume")

            # --- Resume Upload Handling ---
            if resume and resume.filename != '':
                if not resume.filename.lower().endswith('.pdf'):
                    flash("Error: Resumes must be uploaded as PDF files.", "danger")
                    return redirect("/student/edit_profile")
                    
                # Prepend timestamp to prevent filename collisions
                timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
                filename = secure_filename(f"{timestamp}_{resume.filename}")
                
                os.makedirs("static/uploads/resume", exist_ok=True)
                upload_path = os.path.join("static/uploads/resume", filename)
                resume.save(upload_path)
                
                student.resume = upload_path

            # Commit updates to the database
            db.session.commit()
            flash("Profile updated successfully!", "success")
            return redirect("/student/dashboard")
            
        except Exception as e:
            db.session.rollback()
            flash("An error occurred updating your profile. Please check your inputs.", "danger")
            print(f"Profile Update Error: {e}")
            return redirect("/student/edit_profile")

    return render_template("student_profile.html", student=student, active_page='dashboard')

##-----------------------------------Comapany-----------------------------------------
@app.route("/company/dashboard")
@login_required
@role_required('company')   
def comp_dash():
    company = current_user.company_profile
    if not company:
        print("Company profile is missing!")

    current_time = datetime.now()
    active_drives = Job.query.filter(
    Job.company_id == company.id, 
    Job.status == 'APPROVED',
    Job.last_date >= current_time
    ).count()
    
    # Count applications specifically for this company's drives
    total_applicants = Application.query.join(Job).filter(Job.company_id == company.id).count()

    shortlisted_count = Application.query.join(Job).filter(
        Job.company_id == company.id,
        Application.status.in_(['SHORTLISTED', 'INTERVIEW', 'OFFERED'])
    ).count()
    latest_drives = Job.query.filter_by(company_id=company.id).order_by(Job.created_at.desc()).limit(3).all()
    latest_applicants = Application.query.join(Job).filter(Job.company_id == company.id).order_by(Application.date_applied.desc()).limit(3).all()

    return render_template("company_dash.html",
                           company = company,
                           active_drives= active_drives,
                           total_applicants = total_applicants,
                           shortlisted_count = shortlisted_count,
                           latest_drives = latest_drives,
                           latest_applicants = latest_applicants,
                           now = current_time,
                           active_page = "dashboard")

@app.route("/company/edit_profile", methods=['GET', 'POST'])
@login_required
@role_required('company')
def comp_profile():
    company = current_user.company_profile
    
    if request.method == 'POST':
        company.company_name = request.form.get('company_name')
        company.website = request.form.get('website')
        
        # Safely retrieve optional form fields
        company.industry = request.form.get('industry')
        company.location = request.form.get('location')
        company.about_company = request.form.get('description')
        company.hr_contact = request.form.get('hr_contact')
        
        db.session.commit()
        flash("Company profile updated successfully!", "success")
        return redirect("/company/edit_profile")

    return render_template("company_edit_profile.html", 
                           company=company
                           )

@app.route("/company/create_drives", methods=["GET", "POST"])
@login_required
@role_required('company')
def create_drives():
    if request.method == "POST":
        title = request.form.get('job_title')
        job_type = request.form.get('job_type')
        industry = request.form.get('industry')
        location = request.form.get('location')
        salary = request.form.get('salary')
        description = request.form.get('description')
        criteria = request.form.get('criteria')
        deadline_str = request.form.get('last_date')

        if deadline_str:
            deadline_date = datetime.strptime(deadline_str + " 23:59:59", '%Y-%m-%d %H:%M:%S')

        new_job = Job(
            company_id=current_user.company_profile.id,
            job_title=title,
            job_type=job_type,
            industry=industry,
            location=location,
            salary=salary,
            description=description,
            criteria=criteria,
            last_date=deadline_date,
            status='PENDING'
        )

        db.session.add(new_job)
        db.session.commit()
        flash("Drive created successfully! Waiting for Admin approval.", "success")
        return redirect("/company/dashboard")
    return render_template("create_drive.html")

@app.route("/company/drives")
@login_required
@role_required('company')
def comp_drives():
    company= current_user.company_profile

    search_query = request.args.get('search', '')
    status = request.args.get('status', '')
    query = Job.query.filter_by(company_id=company.id)

    if status:
        query = query.filter(Job.status == status)
    drives = query.order_by(Job.created_at.desc()).all()
    if search_query:
        query = query.filter(Job.job_title.ilike(f'%{search_query}%'))

    current_time = datetime.now()

    return render_template("company_drives.html",
                           drives=drives,
                           current_search=search_query,
                           current_status=status,
                           now=current_time,
                           active_page = "manage_drives")

@app.route("/company/drive_details/<int:job_id>")
@login_required
@role_required('company')
def comp_drive_details(job_id):
    drive = Job.query.get_or_404(job_id)
    
    # Security Check: Ensure the drive belongs to the requesting company
    if drive.company_id != current_user.company_profile.id:
        flash("Unauthorized access.", "danger")
        return redirect("/company/drives")
        
    # Reuse the admin drive details template with a company-specific return URL
    return render_template("company_drive_details.html", 
                           drive=drive, 
                           now=datetime.now(), 
                           back_url='/company/drives')

@app.route("/company/reopen_drive/<int:job_id>")
@login_required
@role_required('company')
def reopen_drive(job_id):
    job = Job.query.get_or_404(job_id)
    
    job.status = 'APPROVED' 
    db.session.commit()
    
    flash(f"Drive '{job.job_title}' is now actively accepting applications again.", "success")
    return redirect("/company/drives")

@app.route("/company/close_drive/<int:job_id>")
@login_required
@role_required('company')
def close_drive(job_id):
    job = Job.query.get_or_404(job_id)
    
    job.status = 'CLOSED'
    db.session.commit()
    
    flash(f"Drive '{job.job_title}' has been manually closed.", "info")
    return redirect("/company/drives")

@app.route("/company/applicants")
@login_required
@role_required('company')
def comp_app():
    company = current_user.company_profile

    search_query = request.args.get('search', '')
    drive_id = request.args.get('job_id', '')
    status = request.args.get('status', '')
    query = Application.query.join(Job).join(Student).join(User).filter(
    Job.company_id == company.id
)
    if drive_id:
        query = query.filter(Job.id == drive_id)

    if status:
        query = query.filter(Application.status == status)

    if search_query:
        query = query.filter(
            db.or_(
                Student.full_name.ilike(f"%{search_query}%"),
                Student.branch.ilike(f"%{search_query}%"),
                User.email.ilike(f"%{search_query}%"),
                db.cast(Student.cgpa, db.String).ilike(f"%{search_query}%") # Cast CGPA to string to enable text-based searching
            )
        )
    applicants = query.order_by(Application.date_applied.desc()).all()
    comp_drives = Job.query.filter_by(company_id=company.id).all() 

    return render_template("company_applicants.html",
                           applicants=applicants,
                           comp_drives = comp_drives,
                           current_search=search_query,
                           current_job=drive_id,
                           current_status=status,
                           active_page='applicants')

@app.route("/company/student_profile/<int:student_id>")
@login_required
@role_required('company')
def view_student(student_id):
    student = Student.query.get_or_404(student_id)
    company = current_user.company_profile

    # 1. Fetch all applications the student submitted to this company
    applications = Application.query.join(Job).filter(
        Application.student_id == student.id,
        Job.company_id == company.id
    ).order_by(Application.date_applied.desc()).all()

    # 2. Retrieve the most recent application to determine pipeline state
    latest_app = applications[0] if applications else None
    
    # Extract variables required for dynamic template rendering
    app_status = latest_app.status if latest_app else None
    app_id = latest_app.id if latest_app else None

    return render_template("student_details.html", 
                           student=student, 
                           applications=applications, # Used for application history table
                           app_status=app_status,     # Determines available pipeline actions
                           app_id=app_id,             # Application ID reference for status updates
                           now=datetime.now(),
                           active_page='applicants')

@app.route("/company/update_application/<int:app_id>/<new_status>")
@login_required
@role_required('company')
def update_application(app_id, new_status):
    application = Application.query.get_or_404(app_id)
    
    # Security Check: Verify the application corresponds to a job owned by this company
    if application.job.company_id != current_user.company_profile.id:
        flash("Unauthorized", "danger")
        return redirect("/company/applicants")
        
    valid_statuses = ['SHORTLISTED', 'INTERVIEW', 'OFFERED', 'REJECTED']
    if new_status in valid_statuses:
        application.status = new_status
        db.session.commit()
        flash(f"Candidate status updated to {new_status}", "success")
        
    # Redirect the user back to their previous page location
    return redirect(request.referrer or "/company/applicants")

@app.route("/company/summaries")
@login_required
@role_required('company')
def comp_summaries():
    company = current_user.company_profile
    
    # Only fetch students who got OFFERS from this company
    successful_hires = Application.query.join(Job).filter(
        Job.company_id == company.id,
        Application.status == 'OFFERED'
    ).order_by(Application.date_applied.desc()).all()

    drives = Job.query.filter_by(company_id=company.id).order_by(Job.created_at.desc()).all()

    return render_template("company_summary.html", hires=successful_hires, drives=drives, active_page='summary')


# --- REST API INTEGRATION ---

# ---------------------------------------------------------
# 1. STUDENT APIs
# ---------------------------------------------------------
@app.route('/api/students', methods=['GET'])
def api_get_all_students():
    students = Student.query.all()
    result = [{"id": s.id, "name": s.full_name, "cgpa": s.cgpa} for s in students]
    return jsonify(result), 200

@app.route('/api/students/<int:student_id>', methods=['GET'])
def api_get_student(student_id):
    student = Student.query.get(student_id)
    if not student: return jsonify({"error": "Student not found"}), 404
    return jsonify({"id": student.id, "name": student.full_name, "branch": student.branch, "cgpa": student.cgpa}), 200

@app.route('/api/students', methods=['POST'])
def api_create_student():
    try:
        data = request.get_json()
        
        # Generate default data for required model attributes
        fake_roll = data.get('roll_no', f"API{random.randint(10000, 99999)}")
        fake_email = data.get('email', f"test{random.randint(1000,9999)}@test.com")
        
        new_user = User(email=fake_email, password="apipassword", role="student")
        new_student = Student(
            full_name=data.get('name', 'API User'), 
            branch=data.get('branch', 'CS'), 
            cgpa=data.get('cgpa', 8.0), 
            roll_no=fake_roll,
            Semester=data.get('Semester', 1),
            Phone=data.get('Phone', 1234567890),        # Provide default value for Phone constraint
            resume=data.get('resume', 'api_test.pdf'),  # Provide default value for Resume constraint
            user=new_user
        )
        db.session.add(new_student)
        db.session.commit()
        return jsonify({"message": "Student successfully created", "id": new_student.id}), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"Database error: {str(e)}"}), 400

@app.route('/api/students/<int:student_id>', methods=['PUT'])
def api_update_student(student_id):
    data = request.get_json()
    student = Student.query.get(student_id)
    if not student: return jsonify({"error": "Student not found"}), 404
    if 'cgpa' in data: student.cgpa = data['cgpa']
    if 'branch' in data: student.branch = data['branch']
    db.session.commit()
    return jsonify({"message": "Student successfully updated"}), 200

@app.route('/api/students/<int:student_id>', methods=['DELETE'])
def api_delete_student(student_id):
    student = Student.query.get(student_id)
    if not student: return jsonify({"error": "Student not found"}), 404
    
    # Must delete the associated User profile too to maintain database integrity
    user_record = student.user
    db.session.delete(student)
    if user_record: db.session.delete(user_record)
    
    db.session.commit()
    return jsonify({"message": "Student successfully deleted"}), 200


# ---------------------------------------------------------
# 2. COMPANY APIs
# ---------------------------------------------------------
@app.route('/api/companies', methods=['GET'])
def api_get_all_companies():
    companies = Company.query.all()
    result = [{"id": c.id, "name": c.company_name, "industry": c.industry} for c in companies]
    return jsonify(result), 200

@app.route('/api/companies/<int:company_id>', methods=['GET'])
def api_get_company(company_id):
    company = Company.query.get(company_id)
    if not company: return jsonify({"error": "Company not found"}), 404
    return jsonify({"id": company.id, "name": company.company_name, "industry": company.industry, "status": company.status}), 200

@app.route('/api/companies', methods=['POST'])
def api_create_company():
    try:
        data = request.get_json()
        fake_email = data.get('email', f"comp{random.randint(10000, 99999)}@test.com")
        fake_name = data.get('name', f"API Corp {random.randint(10000, 99999)}") # Append random integer to prevent Unique Constraint violations
        
        new_user = User(email=fake_email, password="apipassword", role="company")
        new_company = Company(company_name=fake_name, industry=data.get('industry', 'Tech'), user=new_user)
        db.session.add(new_company)
        db.session.commit()
        return jsonify({"message": "Company successfully created", "id": new_company.id}), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"Database error: {str(e)}"}), 400

@app.route('/api/companies/<int:company_id>', methods=['PUT'])
def api_update_company(company_id):
    data = request.get_json()
    company = Company.query.get(company_id)
    if not company: return jsonify({"error": "Company not found"}), 404
    if 'status' in data: company.status = data['status']
    db.session.commit()
    return jsonify({"message": "Company successfully updated"}), 200

@app.route('/api/companies/<int:company_id>', methods=['DELETE'])
def api_delete_company(company_id):
    company = Company.query.get(company_id)
    if not company: return jsonify({"error": "Company not found"}), 404
    user_record = company.user
    db.session.delete(company)
    if user_record: db.session.delete(user_record)
    db.session.commit()
    return jsonify({"message": "Company successfully deleted"}), 200


# ---------------------------------------------------------
# 3. APPLICATION APIs
# ---------------------------------------------------------
@app.route('/api/applications', methods=['GET'])
def api_get_all_applications():
    apps = Application.query.all()
    result = [{"id": a.id, "student_id": a.student_id, "job_id": a.job_id, "status": a.status} for a in apps]
    return jsonify(result), 200

@app.route('/api/applications/<int:app_id>', methods=['GET'])
def api_get_application(app_id):
    app_record = Application.query.get(app_id)
    if not app_record: return jsonify({"error": "Application not found"}), 404
    return jsonify({"id": app_record.id, "status": app_record.status, "student_id": app_record.student_id}), 200

@app.route('/api/applications', methods=['POST'])
def api_create_application():
    try:
        data = request.get_json()
        if not data or 'student_id' not in data or 'job_id' not in data:
            return jsonify({"error": "Missing student_id or job_id"}), 400
            
        new_app = Application(student_id=data['student_id'], job_id=data['job_id'], status='APPLIED')
        db.session.add(new_app)
        db.session.commit()
        return jsonify({"message": "Application submitted", "id": new_app.id}), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"Database error: {str(e)}"}), 400

@app.route('/api/applications/<int:app_id>', methods=['PUT'])
def api_update_application(app_id):
    data = request.get_json()
    app_record = Application.query.get(app_id)
    if not app_record: return jsonify({"error": "Application not found"}), 404
    if 'status' in data: app_record.status = data['status']
    db.session.commit()
    return jsonify({"message": f"Status updated to {app_record.status}"}), 200

@app.route('/api/applications/<int:app_id>', methods=['DELETE'])
def api_delete_application(app_id):
    app_record = Application.query.get(app_id)
    if not app_record: return jsonify({"error": "Application not found"}), 404
    db.session.delete(app_record)
    db.session.commit()
    return jsonify({"message": "Application successfully deleted"}), 200