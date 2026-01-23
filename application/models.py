from .database import db # import the db bucket
from flask_login import UserMixin
from datetime import datetime, timezone

class User(db.Model, UserMixin):
    id= db.Column(db.Integer(), primary_key=True)
    username= db.Column(db.String(150), nullable=False, unique= True) # will only get their first name
    email= db.Column(db.String(150), nullable=False, unique= True)
    password= db.Column(db.String(16), nullable=False)
    role= db.Column(db.String(50), nullable=False)

    #Relationships 
    # uselist= False means "One user has only one student profile"
    student_profile= db.relationship('Student', backref='user', uselist=False)
    company_profile= db.relationship('Company', backref='user', uselist=False)

class Student(db.Model):
    id= db.Column(db.Integer(), primary_key=True)

    # This Foreign Key links the profile to the Login Table
    user_id= db.Column(db.Integer(), db.ForeignKey('user.id'), nullable=False)
    full_name= db.Column(db.String(150), nullable=False)
    branch= db.Column(db.String(50), nullable= False)
    cgpa= db.Column(db.Float, nullable=False)
    resume= db.Column(db.String(200), nullable=False) # we will store the filename here

    # Relationships
    application= db.relationship('Application', backref='student', lazy=True) #using lazy so tht it doesn't load all the data immediatelly, So using it would make the application faster and saves the memory

class Company(db.Model):
    id= db.Column(db.Integer(), primary_key= True)

    # This foreignkey links the profile to the login table
    user_id= db.Column(db.Integer(), db.ForeignKey("user.id"), nullable= False)
    name= db.Column(db.String(150), nullable=False)
    website= db.Column(db.String())
    hr_name= db.Column(db.String())
    status= db.Column(db.String(50), default='pending')
    #Relationships
    jobs= db.relationship('Job', backref='company', lazy=True)

#placement drive
class Job(db.Model):
    id= db.Column(db.Integer(), primary_key=True)
    company_id= db.Column(db.Integer(), db.ForeignKey("company.id"), nullable= False)

    title= db.Column(db.String(), nullable=False)
    description= db.Column(db.Text, nullable= False)
    criteria= db.Column(db.String())
    salary= db.Column(db.String())
    last_date= db.Column(db.Date, nullable=False)

    #Relationships
    applications= db.relationship('Application', backref='job', lazy=True)

# The Connector
class Application(db.Model):
    id = db.Column(db.Integer(), primary_key= True)
    job_id= db.Column(db.Integer(), db.ForeignKey('job.id'), nullable= False)
    student_id= db.Column(db.Integer(), db.ForeignKey("student.id"), nullable=False)

    date_applied= db.Column(db.DateTime, default=datetime.now(timezone.utc))
    status= db.Column(db.String(50), default='applied')