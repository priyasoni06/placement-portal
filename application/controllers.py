from flask import Flask, request, render_template, flash, redirect, url_for, jsonify
from flask import current_app as app
from .models import *
# ---------Security----------------------
from flask_login import login_required, current_user, login_user, logout_user
from werkzeug.utils import secure_filename 
from werkzeug.security import generate_password_hash, check_password_hash
from application.functions import *

import random # using in Apis
import os # for resume files saving
from sqlalchemy import or_

app.config["SECRET_KEY"] = "8f42a7305491794b8b5f74c456b8500a" ## to use "flash" funct. cause it uses cookies and session

# --- GLOBAL SECURITY CHECKPOINT ---
@app.before_request
def enforce_blacklist():
    # Only check users who are currently logged in
    if current_user.is_authenticated:
        
        # 1. Catch Blacklisted Companies
        if current_user.role == 'company' and current_user.company_profile.status == 'BLACKLISTED':
            logout_user() # Destroy their session cookie!
            flash("Your company account has been Blacklisted by the Admin.", "danger")
            return redirect("/login")
            
        # 2. Catch Blacklisted Students (Bonus upgrade for your student security!)
        if current_user.role == 'student' and current_user.student_profile.status == 'BLACKLISTED':
            logout_user() 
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
            # if this_user.password == pwd:
            if check_password_hash(this_user.password, pwd): # HAshing
                #------ Start SESSION -----
                login_user(this_user) # Here is a cookie (Key Card) for browser"
                if this_user.role == "admin":
                    return redirect(url_for("admin_dash"))
                if this_user.role == "student":
                    if this_user.student_profile.status == 'BLACKLISTED':
                        logout_user() # Kick them out
                        flash("Your account has been Blacklisted. Please contact Admin.", "danger")
                        return redirect(url_for("login"))
                    return redirect(url_for("stud_dash"))
                if this_user.role == "company":
                    if this_user.company_profile.status=="PENDING":
                        flash("Awaiting admin approval", "warning")
                        return render_template(url_for("login"))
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

# DO MUST NAME AND ALL ENTRIES TO FILL (EXCEPT RESUME)
@app.route("/register_student", methods= ["GET", "POST"])
def stud_register():
    if request.method== "POST":
        # flash("Use student mail for registeration")
        roll_no = request.form.get("roll_no")
        username= request.form["username"]
        email= request.form["email"]
        pwd= request.form.get("pwd")
        branch= request.form["branch"]
        cgpa= request.form["cgpa"]
        sem= request.form["sem"]
        # Restrict the phone no. to 10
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
            # ------------- Resume Handling ----------------------------------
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
            new_user= User(email=email, password=hashed_pwd, role='company') # to use pwd_hash= generate_passwprd_hash(pwd)
            new_company= Company(company_name=company_name, website=url, hr_contact=contact, location=location, industry=industry, about_company= info, user= new_user, hr_name = hr_name)
            db.session.add(new_company)
            db.session.commit()
            flash("Registration successful! Please wait for Admin approval.", "success")
            return redirect(url_for("homepage"))# or should i add another page for company till they can know there status for registeration, if its approved by the admin or not?
    return render_template("register_company.html")

@app.route("/logout")
@no_cache
def logout():
    logout_user()
    flash("you have been logged out", "info")
    return redirect("/homepage")


@app.route("/admin/dashboard")
@login_required # even before admin_dash run, it checks if the user is logged in or not
@no_cache
def admin_dash():
    if current_user.role != 'admin':
        flash("Access Denied", "danger")
        return redirect("/homepage")
    # getting the id directly frm the session
    admin= current_user.admin_profile
   
    # it replaces this admin = Admin.query.filter_by(user_id=user_id).first()
    
    # ------------- Clean Counts (For cards)----------------------------------------------
    total_students = Student.query.filter_by(status="ACTIVE").count()
    total_companies= Company.query.filter_by(is_active=True).count()

    # Jobs: Only count Approved jobs that haven't expired yet
    active_jobs = Job.query.filter(Job.status == 'APPROVED', Job.last_date >= datetime.now()).count() 

    # Applications: (Optional) Maybe only count applications for active jobs?
    total_apps= Application.query.count()

    # ------------- separate numbers for the warnings in cards------------------------------------------
    pending_comp = Company.query.filter_by(status='PENDING').count()
    pending_jobs = Job.query.filter_by(status='PENDING').count()


    # ---------------------Table Data-----------------------------
    comp_req= Company.query.filter_by(status="PENDING").all()
    job_req= Job.query.filter_by(status="PENDING").all()
    return render_template(
        "admin_dash.html", 
        admin=admin, 
        
        # The Big Numbers
        total_students=total_students,
        total_companies=total_companies,
        active_jobs=active_jobs,
        total_apps=total_apps,

        # The Warning Badges
        pending_comp=pending_comp,
        pending_jobs=pending_jobs,

        # The Table Lists
        comp_req=comp_req,
        job_req=job_req,
        active_page = 'admin_dash'
    )



@app.route("/admin/companies")
@login_required
@no_cache
def admin_companies():
    
    if current_user.role!= 'admin':
        flash("Access Denied", "danger")
        return redirect("/homepage")
    
    search_query = request.args.get('search', '')
    status = request.args.get('status','')
    joined_after = request.args.get('joined_after', '')

    ## AFTER WE ADD THE COLUMN IN MODEL
    industry = request.args.get('industry', '')
    location = request.args.get('location', '')
    
    query = Company.query
    if status:
        query = query.filter(Company.status == status)

    if industry:
        query = query.filter(Company.industry.ilike(f'%{industry}%'))
    if location:
        query = query.filter(Company.industry.ilike(f'%{location}%'))

    if joined_after: #string → parse → time
        try: 
            date_obj = datetime.strptime(joined_after, '%Y-%m-%d')
            query = query.filter(Company.created_at >= date_obj)
        except ValueError:
            pass ## should raise an error for invalid search......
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
def admin_view_company(company_id):
    if current_user.role != 'admin':
        return redirect("/homepage")
        
    company = Company.query.get_or_404(company_id)
    return render_template("as_company_details.html", company=company)

@app.route("/approve/company/<int:company_id>")
@login_required
def approve_comp(company_id):
    if current_user.role!='admin':
        flash("Unauthorized", "danger")
        return redirect('/login')
    company = Company.query.get_or_404(company_id)
    company.status = 'APPROVED'
    db.session.commit()
    flash(f"{company.company_name} has been approved!", 'success')
    return redirect(f"/admin/companies")

@app.route("/reject/company/<int:company_id>")
@login_required
def reject_comp(company_id):
    if current_user.role!='admin':
        flash("Unauthorized", "danger")
        return redirect('/login')
    company = Company.query.get_or_404(company_id)
    company.status = 'REJECTED'
    db.session.commit()
    flash(f"{company.company_name} has been rejected!", 'danger')
    return redirect(f"/admin/companies")

@app.route("/admin/blacklist_company/<int:company_id>")
@login_required
def blacklist_company(company_id):
    if current_user.role != 'admin':
        flash("Access Denied", "danger")
        return redirect("/homepage")
        
    company = Company.query.get_or_404(company_id)
    
    company.status = 'BLACKLISTED'
    db.session.commit()
    
    flash(f"{company.company_name} has been officially blacklisted.", "danger")
    return redirect("/admin/companies")

# @app.route("/admin/reactivate_company/<int:company_id>")
# @login_required
# def reactivate_company(company_id):
#     if current_user.role != 'admin':
#         flash("Access Denied", "danger")
#         return redirect("/homepage")
        
#     company = Company.query.get_or_404(company_id)
#     company.status = 'APPROVED'
#     db.session.commit()
    
#     flash(f"{company.company_name} has been reactivated and can log in.", "success")
#     return redirect("/admin/companies")

@app.route("/approve/drive/<int:drive_id>")
@login_required
def approve_drive(drive_id):
    if current_user.role!= "admin":
        flash("Unauthorized", "danger")
        return redirect('/login')
    drive = Job.query.get_or_404(drive_id) 
    drive.status = 'APPROVED'
    db.session.commit()
    flash(f"{drive.job_title} job posting from {drive.company.company_name} has been approved!", 'success')
    return redirect('/admin/dashboard')

@app.route("/reject/drive/<int:drive_id>")
@login_required
def reject_drive(drive_id):
    if current_user.role!= "admin":
        flash("Unauthorized", "danger")
        return redirect('/login')
    drive = Job.query.get_or_404(drive_id) 
    drive.status = 'REJECTED'
    db.session.commit()
    flash(f"{drive.job_title} job posting from {drive.company.company_name} has been rejected!", 'danger')
    return redirect('/admin/dashboard')

@app.route("/admin/drive_details/<int:drive_id>")
@login_required
@no_cache
def admin_drive_details(drive_id):
    if current_user.role != 'admin':
        flash("Access Denied", "danger")
        return redirect("/homepage")
        
    drive = Job.query.get_or_404(drive_id)
    
    return render_template("company_drive_details.html", now=datetime.now(),drive=drive, back_url='/admin/manage_drives')

@app.route("/admin/students")
@login_required
@no_cache
def admin_students():
    # Security Check
    if current_user.role!= 'admin':
        flash("Access Denied", "danger")
        return redirect("/homepage")
    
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
                Student.full_name.ilike(f'%{search_query}%'), #-----chech out when we change the student model------------------>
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
def admin_view_student(student_id):
    if current_user.role != "admin":
        return redirect("/homepage")
        
    student = Student.query.get_or_404(student_id)
    
    return render_template("student_details.html", 
                           student=student)

@app.route("/admin/blacklist_student/<int:student_id>")
@login_required
def blacklist_student(student_id):
    if current_user.role != 'admin':
        flash("Access Denied", "danger")
        return redirect("/homepage")
        
    student = Student.query.get_or_404(student_id)
    
    student.status = 'BLACKLISTED'
    db.session.commit()
    
    flash(f"{student.full_name} has been blacklisted.", "danger")
    return redirect("/admin/students")

@app.route("/admin/reactivate_student/<int:student_id>")
@login_required
def reactivate_student(student_id):
    if current_user.role != 'admin':
        flash("Access Denied", "danger")
        return redirect("/homepage")
        
    student = Student.query.get_or_404(student_id)
    
    student.status = 'ACTIVE'
    db.session.commit()
    
    flash(f"{student.full_name} has been Reactivated.", "success")
    return redirect("/admin/students")

@app.route("/admin/manage_drives")
@login_required
@no_cache
def manage_drives():
    if current_user.role != 'admin':
        return redirect("/homepage")
        
    search_query = request.args.get('q', '')
    status_filter = request.args.get('status', '')
    
    # We only want to show APPROVED or CLOSED drives here (Pending ones are on the dashboard)
    # THE FIX: Join the Company table and explicitly exclude Blacklisted companies!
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
    current_time = datetime.now() # Using local naive time to avoid crashes
    
    return render_template("admin_manage_drives.html", 
                           drives=drives, 
                           now=current_time, 
                           current_status=status_filter,
                           current_search=search_query,
                           active_page='manage_drives')

@app.route("/admin/drive_analytics/<int:drive_id>")
@login_required
def drive_analytics(drive_id):
    if current_user.role != 'admin':
        return redirect("/homepage")
        
    drive = Job.query.get_or_404(drive_id)
    # Fetch all applications for this specific drive
    applications = Application.query.filter_by(job_id=drive_id).order_by(Application.date_applied.desc()).all()
    
    return render_template("admin_drive_analytics.html", drive=drive, applications=applications)

@app.route("/admin/suspend_drive/<int:drive_id>")
@login_required
def suspend_drive(drive_id):
    if current_user.role != 'admin':
        return redirect("/homepage")
       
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

@app.route("/admin/summaries")
@login_required
def admin_summaries():
    if current_user.role != 'admin':
        return redirect("/homepage")

    # --- DATA FOR CHART ---
    total_postings = Job.query.count()
    total_applications = Application.query.count()
    total_placements = Application.query.filter_by(status='OFFERED').count()

    return render_template(
        "admin_summaries.html",
        total_postings=total_postings,
        total_applications=total_applications,
        total_placements=total_placements,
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
    ## <--------Dashboard_stats--------------------------------------------------------------------->
    student = current_user.student_profile
    applied_count = Application.query.filter_by(student_id=student.id).count()
    total_drives = Job.query.filter_by(status='APPROVED').count() # Count all globally approved jobs

    ## <------------checking for offers and others----------------------------------------------------------------->
    offers = Application.query.filter_by(student_id=student.id, status='OFFERED').all() # or maybe choose SELECTED..?
    shortlisted_apps = Application.query.filter(
        Application.student_id == student.id,
        Application.status.in_(['SHORTLISTED', 'INTERVIEW'])
    ).all()
    current_time = datetime.now()
    latest_jobs = Job.query.filter(Job.status == 'APPROVED', Job.last_date >= current_time).order_by(Job.created_at.desc()).limit(2).all() # --- 3. Latest Drives Feed ---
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
def drives():
    if current_user.role != "student":
        return redirect("/homepage")

    student = current_user.student_profile
    
    search_query = request.args.get('search', '')
    status_filter = request.args.get('status', 'ALL')

    query = Job.query.join(Company)

    # THE FIX: Instantly hide jobs from blacklisted companies from students!
    query = query.filter(Company.status != 'BLACKLISTED')

    current_time = datetime.now()

    if status_filter == 'ACTIVE':
        query = query.filter(Job.status == "APPROVED", Job.last_date >= current_time)
    elif status_filter == 'SUSPENDED':
        query = query.filter(
                db.and_(Job.status == 'SUSPENDED', Job.last_date < current_time)
        )
        
    elif status_filter == "ENDED":
        # Ended means it was manually closed, OR the deadline passed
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
def stud_drive_details(job_id):
    if current_user.role != "student":
        return redirect("/homepage")

    drive = Job.query.get_or_404(job_id)
    student = current_user.student_profile

    # Check if the student has ALREADY applied to this job
    existing_application = Application.query.filter_by(job_id=drive.id, student_id=student.id).first()

    return render_template("student_drive_details.html", 
                           drive=drive, 
                           application=existing_application,
                           now=datetime.now(),
                           active_page='drives')

@app.route("/student/apply/<int:job_id>", methods=["POST"])
@login_required
def apply_drive(job_id):
    if current_user.role != "student":
        return redirect("/homepage")
        
    drive = Job.query.get_or_404(job_id)
    student = current_user.student_profile
    
    current_time = datetime.now()
    #backend validation 
    if drive.status != 'APPROVED' or (drive.last_date and drive.last_date < current_time):
        flash("This drive is no longer accepting applications.", "danger")
        return redirect(f"/student/drive_details/{job_id}")
        
    #  Did they already apply?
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
    if app.student_id != current_user.student_profile.id:
        return redirect("/student/dashboard")
        
    app.status = 'ACCEPTED' # Update the application status
    current_user.student_profile.is_placed = True # UPDATE THE STUDENT TO PLACED!
    db.session.commit()
    
    flash("Congratulations! You have accepted the offer.", "success")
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
def stud_applications():
    if current_user.role != "student":
        return redirect("/homepage")

    student = current_user.student_profile
    search_query = request.args.get('search', '')
    status_filter = request.args.get('status', '')
    drive_status_filter = request.args.get('drive_status', '')

    query = Application.query.join(Job).join(Company).filter(Application.student_id == student.id)

    if status_filter:
        query = query.filter(Application.status == status_filter)

    # THE FIX: Smart filtering for the Drive Status Dropdown
    if drive_status_filter:
        current_time = datetime.now()
        
        if drive_status_filter == 'APPROVED':
            # Live Drives: Approved + Not Blacklisted + (No Deadline OR Deadline hasn't passed)
            query = query.filter(Job.status == 'APPROVED', Company.status != 'BLACKLISTED', db.or_(Job.last_date == None, Job.last_date >= current_time))
            
        elif drive_status_filter == 'SUSPENDED':
            # Paused Drives: Suspended + Not Blacklisted
            query = query.filter(Job.status == 'SUSPENDED', Company.status != 'BLACKLISTED')
            
        elif drive_status_filter == 'CLOSED':
            # Ended Drives: Manually Closed OR (Approved but Deadline Passed)
            query = query.filter(Company.status != 'BLACKLISTED', db.or_(Job.status == 'CLOSED', db.and_(Job.status == 'APPROVED', Job.last_date != None, Job.last_date < current_time)))
            
        elif drive_status_filter == 'BLACKLISTED':
            # Canceled Drives: The company was blacklisted by Admin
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
    count_offers = Application.query.filter_by(student_id=student.id, status='OFFERED').count()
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
def edit_profile():
    if current_user.role != "student":
        return redirect("/homepage")
        
    student = current_user.student_profile

    if request.method == 'POST':
        try:
            # Match models.py exactly (Phone and Semester are capitalized in your model)
            student.Phone = request.form.get('phone')
            student.cgpa = float(request.form.get('cgpa'))
            student.Semester = int(request.form.get("sem"))
            
            resume = request.files.get("resume")

            #------- Resume Upload Logic -------
            if resume and resume.filename != '':
                if not resume.filename.lower().endswith('.pdf'):
                    flash("Error: Resumes must be uploaded as PDF files.", "danger")
                    return redirect("/student/edit_profile")
                    
                # Add timestamp so files with the same name don't overwrite each other
                timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
                filename = secure_filename(f"{timestamp}_{resume.filename}")
                
                os.makedirs("static/uploads/resume", exist_ok=True)
                upload_path = os.path.join("static/uploads/resume", filename)
                resume.save(upload_path)
                
                # Update the database column
                student.resume = upload_path

            # UNCOMMENTED: Actually save the changes to the database!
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

    # alerting thm if the admin hasn't approved their account yet
    # if company.status != 'APPROVED':
    #     flash("Your account is currently pending admin approval. You can prepare drives, but they won't be visible to students yet.", "warning")
    current_time = datetime.now()
    active_drives = Job.query.filter(
    Job.company_id == company.id, 
    Job.status == 'APPROVED',
    Job.last_date >= current_time
    ).count()
    # joining Job to Application so tht we only count applications for THIS company's jobs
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
def comp_profile():
    if current_user.role != "company":
        return redirect("/homepage")
        
    company = current_user.company_profile
    
    if request.method == 'POST':
        company.company_name = request.form.get('company_name')
        company.website = request.form.get('website')
        
        # use .get() so if the column doesn't exist yet, it just returns None without crashing
        company.industry = request.form.get('industry')
        company.location = request.form.get('location')
        company.about_company = request.form.get('description')
        company.hr_contact = request.form.get('hr_contact')
        # company.hr_name = request.form.get('hr_name')
        
        # Save to database
        db.session.commit()
        flash("Company profile updated successfully!", "success")
        return redirect("/company/edit_profile")

    return render_template("company_edit_profile.html", 
                           company=company
                           )

@app.route("/company/create_drives", methods=["GET", "POST"])
def create_drives():
    if current_user.role!= "company":
        return redirect("/homepage")
    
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
def comp_drives():
    if current_user.role!= "company":
        return redirect("/homepage")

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
    
    # SECURITY FIX: Make sure Company A can't view Company B's drive!
    if drive.company_id != current_user.company_profile.id:
        flash("Unauthorized access.", "danger")
        return redirect("/company/drives")
        
    # THE FIX: Render the ADMIN html, but pass the COMPANY back link!
    return render_template("company_drive_details.html", 
                           drive=drive, 
                           now=datetime.now(), 
                           back_url='/company/drives')

@app.route("/company/reopen_drive/<int:job_id>")
@login_required
def reopen_drive(job_id):
    if current_user.role != "company":
        return redirect("/homepage")
        
    job = Job.query.get_or_404(job_id)
    
    job.status = 'APPROVED' 
    db.session.commit()
    
    flash(f"Drive '{job.job_title}' is now actively accepting applications again.", "success")
    return redirect("/company/drives")

@app.route("/company/close_drive/<int:job_id>")
@login_required
def close_drive(job_id):
    if current_user.role != "company":
        return redirect("/homepage")
        
    job = Job.query.get_or_404(job_id)
    
    job.status = 'CLOSED'
    db.session.commit()
    
    flash(f"Drive '{job.job_title}' has been manually closed.", "info")
    return redirect("/company/drives")

@app.route("/company/applicants")
@login_required
def comp_app():
    if current_user.role != "company":
        return redirect("/homepage")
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
                db.cast(Student.cgpa, db.String).ilike(f"%{search_query}%") # cast CGPA to a string, so it can be searched like txt without datatype err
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
def view_student(student_id):
    if current_user.role != "company":
        return redirect("/homepage")
    
    student = Student.query.get_or_404(student_id)

    return render_template("student_details.html", student=student, active_page='applicants')

@app.route("/company/update_application/<int:app_id>/<new_status>")
@login_required
def update_application(app_id, new_status):
    if current_user.role != "company":
        return redirect("/homepage")
        
    application = Application.query.get_or_404(app_id)
    
    # Security: Ensure this application belongs to a job posted by this company!
    if application.job.company_id != current_user.company_profile.id:
        flash("Unauthorized", "danger")
        return redirect("/company/applicants")
        
    valid_statuses = ['SHORTLISTED', 'INTERVIEW', 'OFFERED', 'REJECTED']
    if new_status in valid_statuses:
        application.status = new_status
        db.session.commit()
        flash(f"Candidate status updated to {new_status}", "success")
        
    # request.referrer sends them back to the exact page they clicked the button from!
    return redirect(request.referrer or "/company/applicants")

@app.route("/company/history")
@login_required
def comp_history():
    if current_user.role != "company":
        return redirect("/homepage")
        
    company = current_user.company_profile
    
    # Only fetch students who got OFFERS from this company
    successful_hires = Application.query.join(Job).filter(
        Job.company_id == company.id,
        Application.status == 'OFFERED'
    ).order_by(Application.date_applied.desc()).all()

    return render_template("company_history.html", hires=successful_hires, active_page='history')


# =========================================================
# MILESTONE: REST API INTEGRATION (15 Endpoints)
# Entities: Students, Companies, Applications
# Methods: GET (All), GET (One), POST, PUT, DELETE
# =========================================================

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
        
        # Dynamically generate fake data for ALL required models.py columns
        fake_roll = data.get('roll_no', f"API{random.randint(10000, 99999)}")
        fake_email = data.get('email', f"test{random.randint(1000,9999)}@test.com")
        
        new_user = User(email=fake_email, password="apipassword", role="student")
        new_student = Student(
            full_name=data.get('name', 'API User'), 
            branch=data.get('branch', 'CS'), 
            cgpa=data.get('cgpa', 8.0), 
            roll_no=fake_roll,
            Semester=data.get('Semester', 1),
            Phone=data.get('Phone', 1234567890),        # <-- FIXED: Added missing Phone constraint
            resume=data.get('resume', 'api_test.pdf'),  # <-- FIXED: Added missing Resume constraint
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
        fake_name = data.get('name', f"API Corp {random.randint(10000, 99999)}") # <-- FIXED: Prevents Unique Constraint crashes
        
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