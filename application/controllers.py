from flask import Flask, request, render_template, flash, redirect, session
from flask import current_app as app
from .models import *
# ---------Security----------------------
from flask_login import login_required, current_user, login_user, logout_user
from werkzeug.utils import secure_filename 
from application.functions import *

import os # for resume files saving

from sqlalchemy import or_

app.config["SECRET_KEY"] = "8f42a7305491794b8b5f74c456b8500a" ## to use "flash" funct. cause it uses cookies and session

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
            if this_user.password == pwd:
                #------ Start SESSION -----
                login_user(this_user) # Here is a cookie (Key Card) for browser"
                if this_user.role == "admin":
                    return redirect("/admin/dashboard")
                if this_user.role == "student":
                    return render_template("student_dash.html")
                if this_user.role == "company":
                    if not this_user.company.status:
                        flash("Awaiting admin approval", "warning")
                        return redirect("/login")
                    return render_template("company_dash.html")
                else:
                    flash("Invalid login", "danger")
                    return redirect("/homepage")
            else:
                flash("Invalid password", "danger")
                return redirect("/login")
        else:
            flash("Account not found!, Please register account first", "danger")
            return redirect("/homepage")
    return render_template("login.html")

@app.route("/register_student", methods= ["GET", "POST"])
def stud_register():
    if request.method== "POST":
        flash("Use student mail for registeration")
        username= request.form["username"]
        email= request.form["email"]
        pwd= request.form.get("pwd")
        branch= request.form["branch"]
        cgpa= request.form["cgpa"]
        sem= request.form["sem"]
        phone= request.form["phone"]
        resume= request.files.get("resume")
        this_user= User.query.filter_by(email=email).first()
        if this_user:
            flash("This account already exists!, Please login", "info")
            return redirect("/login")
        else:
            # ------------- Resume Handling ----------------------------------
            if resume and resume.filename:
                filename= secure_filename(resume.filename)
                upload_path = os.path.join("static/uploads", filename)
                resume.save(upload_path)
            else:
                upload_path = None
            
            new_user= User(email=email, password= pwd, role="student")
            new_student= Student(full_name=username, branch=branch, cgpa=cgpa, Semester=sem, Phone=phone, resume=upload_path, user= new_user)
            db.session.add(new_student)
            db.session.commit()
            flash("This account has been created, successfully!", "success")
            return redirect("/login")
    return render_template("register_student.html")

@app.route("/register_company", methods= ["GET", "POST"])
def company_register():
    if request.method== "POST":
        company_name = request.form["company_name"]
        email= request.form["email"]
        pwd= request.form.get("pwd")
        url= request.form["url"]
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
            new_user= User(email=email, password=pwd, role='company') # to use pwd_hash= generate_passwprd_hash(pwd)
            new_company= Company(company_name=company_name, website=url, hr_contact=contact, about_company= info, user= new_user)
            db.session.add(new_company)
            db.session.commit()
            flash("Registration successful! Please wait for Admin approval.", "success")
            return redirect("/") # or should i add another page for company till they can know there status for registeration, if its approved by the admin or not?
    return render_template("register_company.html")

@app.route("/logout")
@no_cache
def logout():
    logout_user()
    flash("you have been logged out", "info")
    return redirect("/homepage")

@app.route("/admin_dash1")
def admin_dash1():
    return render_template("admin_dash1.html")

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
    total_companies= Company.query.filter_by(status='APPROVED', is_active=True).count()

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
        job_req=job_req
    )

@app.route("/admin/companies")
@login_required
@no_cache
def admin_companies():
    # Security Check
    if current_user.role!= 'admin':
        flash("Access Denied", "danger")
        return redirect("/homepage")
    
    companies = Company.query.filter(Company.status == 'APPROVED').all()

    return render_template("admin_companies.html", companies=companies)

@app.route("/approve/companie/<int:company_id>")
@login_required
def approve_comp(company_id):
    if current_user.role!='admin':
        flash("Unauthorized", "danger")
        return redirect('/login')
    company = Company.query.get_or_404(company_id)
    company.status = 'APPROVED'
    db.session.commit()
    flash(f"{company.company_name} has been approved!", 'success')
    return redirect(f"/admin/dashboard")

@app.route("/reject/companie/<int:company_id>")
@login_required
def reject_comp(company_id):
    if current_user.role!='admin':
        flash("Unauthorized", "danger")
        return redirect('/login')
    company = Company.query.get_or_404(company_id)
    company.status = 'REJECTED'
    db.session.commit()
    flash(f"{company.company_name} has been rejected!", 'danger')
    return redirect(f"/admin/dashboard")

@app.route("/admin/students")
@login_required
@no_cache
def admin_studnets():
    # Security Check
    if current_user.role!= 'admin':
        flash("Access Denied", "danger")
        return redirect("/homepage")
    
    students = Student.query.all()
    return render_template("admin_students.html", students=students)


@app.route("/admin/manage_drives")
@login_required
@no_cache
def manage_drives():
    return render_template("admin_drives.html")

@app.route("/approve/drive/<int:drive_id>")
@login_required
def approve_drive(drive_id):
    if current_user.role != 'admin':
        return redirect('/login')
        
    drive = Job.query.get_or_404(drive_id)
    drive.status = 'APPROVED'
    db.session.commit()
    
    flash("Drive approved! Students can now apply.", "success")
    return redirect('/admin_drives') # redirect back to the grid

@app.route('/student_drives')
def drives():
    return render_template('student_drives.html')