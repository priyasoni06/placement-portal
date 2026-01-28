from flask import Flask, request, render_template, flash, redirect, session
from flask import current_app as app
from .models import *
from werkzeug.utils import secure_filename # for security purposes
import os # for resume files saving

app.config["SECRET_KEY"] = "8f42a7305491794b8b5f74c456b8500a" ## to use "flash" funct. cause it uses cookies and session


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method== "POST":
        email= request.form["email"]
        pwd= request.form.get("pwd")
        this_user= User.query.filter_by(email= email).first()
        if this_user:
            if this_user.password == pwd:
                if this_user.role == "admin":
                    return render_template("admin_dash.html")
                if this_user.role == "student":
                    return render_template("student_dash.html")
                if this_user.role == "company":
                    if not this_user.company.approval_status:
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

