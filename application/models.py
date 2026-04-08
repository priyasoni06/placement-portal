from .database import db # import the db bucket
from flask_login import UserMixin
from datetime import datetime, timezone

#authentication & authorization
class User(db.Model, UserMixin):
    id= db.Column(db.Integer(), primary_key=True)
    email= db.Column(db.String(150), nullable=False, unique= True)
    password= db.Column(db.String(255), nullable=False)
    role= db.Column(db.String(50), nullable=False)

    #Relationships 
    # uselist= False means "One user has only one student profile"
    admin_profile = db.relationship('Admin', backref='user', uselist=False)
    student_profile= db.relationship('Student', backref='user', uselist=False)
    company_profile= db.relationship('Company', backref='user', uselist=False)

class Admin(db.Model):
    id = db.Column(db.Integer(), primary_key=True)
    user_id= db.Column(db.Integer(), db.ForeignKey('user.id'), nullable=False)
    ## Add a column for admin to make announcements, and seperate it for students and company
    full_name= db.Column(db.String(150), default= 'Administration')
    created_at= db.Column(db.DateTime(), default= datetime.now(timezone.utc))

# Student and Company - domain data
class Student(db.Model):
    id= db.Column(db.Integer(), primary_key=True)

    # This Foreign Key links the profile to the Login Table
    user_id= db.Column(db.Integer(), db.ForeignKey('user.id'), nullable=False)
    full_name= db.Column(db.String(150), nullable=False) # should we go with first name and last name instead....?
    roll_no = db.Column(db.String(50), nullable=True, unique=True) 
    branch= db.Column(db.String(50), nullable= False)
    cgpa= db.Column(db.Float(), nullable=False)
    Semester= db.Column(db.Integer(), nullable=False) # may change it t o the string(20)
    Phone= db.Column(db.Integer(), nullable=False)
    resume= db.Column(db.String(200), nullable=False) # if given time than also track resume_upload time
    resume_updated_at = db.Column(db.DateTime(), default=datetime.now(timezone.utc), onupdate=datetime.now(timezone.utc))

    ## profile_pic = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(), default='ACTIVE', nullable= False)
    is_placed = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime(), default= datetime.now(timezone.utc))

    # Relationships
    application= db.relationship('Application', backref='student', lazy=True) #using lazy so tht it doesn't load all the data immediatelly, So using it would make the application faster and saves the memory

class Company(db.Model):
    id= db.Column(db.Integer(), primary_key= True)
    # This foreignkey links the profile to the login table
    user_id= db.Column(db.Integer(), db.ForeignKey("user.id"), nullable= False)

    company_name= db.Column(db.String(150), nullable=False, unique= True) 
    website= db.Column(db.String())
    hr_name = db.Column(db.String(150))
    hr_contact= db.Column(db.String())
    industry = db.Column(db.String(100))
    location = db.Column(db.String(150))
    about_company= db.Column(db.Text)

    status= db.Column(db.String(20), default='PENDING')
    is_active= db.Column(db.Boolean, default= True, nullable= False) # JOB status
    created_at= db.Column(db.DateTime(), default= datetime.now(timezone.utc))

    #Relationships
    jobs= db.relationship('Job', backref='company', lazy=True)

#placement drive
class Job(db.Model):
    id= db.Column(db.Integer(), primary_key=True)
    company_id= db.Column(db.Integer(), db.ForeignKey("company.id"), nullable= False)

    job_title= db.Column(db.String(), nullable=False)
    industry= db.Column(db.String())
    location= db.Column(db.String())
    job_type= db.Column(db.String())  # Full-time / Intern / Remote
    
    description= db.Column(db.Text, nullable= False)
    criteria= db.Column(db.String())
    salary= db.Column(db.String())
    last_date= db.Column(db.DateTime, nullable=False)

    status = db.Column(db.String(20), default= 'PENDING')

    created_at = db.Column(db.DateTime, default= datetime.now(timezone.utc)) # when company created the job
    approved_at = db.Column(db.DateTime, nullable = True) # when admin approved it 

    #Relationships
    applications= db.relationship('Application', backref='job', lazy=True)

# The Connector
class Application(db.Model):

    id = db.Column(db.Integer(), primary_key= True)
    job_id= db.Column(db.Integer(), db.ForeignKey('job.id'), nullable= False)
    student_id= db.Column(db.Integer(), db.ForeignKey("student.id"), nullable=False)

    date_applied= db.Column(db.DateTime, default= datetime.now(timezone.utc))
    status= db.Column(db.String(20), default='APPLIED')

    __table_args__ = (db.UniqueConstraint('student_id', 'job_id', name = 'unique_student_job'), ) #composite unique constraint to ensure that a student can apply to a job only once, enforcing data integrity at the database level.
    
    # One-to-One: One Application -> One Placement offer
    placement = db.relationship('Placement', backref='application', uselist=False)

# Final placement history
class Placement(db.Model):
    id = db.Column(db.Integer(), primary_key= True)
    application_id = db.Column(db.Integer(), db.ForeignKey('application.id'), nullable= False)
    package = db.Column(db.String(100))
    joining_date = db.Column(db.DateTime(), default = lambda: datetime.now(timezone.utc))
    ## add if a student is placed or not, to admin_student too

# class Announcement(db.Model):
#     id = db.Column(db.Integer(), primary_key=True)
#     title = db.Column(db.String(200), nullable=False)
#     message = db.Column(db.Text, nullable=False)
#     target_audience = db.Column(db.String(50), default='ALL') # 'STUDENTS', 'COMPANIES', or 'ALL'
#     created_at = db.Column(db.DateTime(), default=datetime.now(timezone.utc))