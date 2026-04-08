from functools import wraps
from flask import make_response, redirect, flash, url_for
from flask_login import current_user
from datetime import datetime

def no_cache(view):
    @wraps(view) # Identity Protector
    def no_cache_wrapper(*args, **kwargs): # The Wrapper (Inner Function)
        response = make_response(view(*args, **kwargs)) # converts that return value into a proper Flask Response object
        response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        return response
    return no_cache_wrapper

# def student_required(view):
#     @wraps(view)
#     def wrapper(*args, **kwargs):
#         if not current_user.is_authenticated:
#             return redirect(url_for("login"))

#         if current_user.role != "student": #change it to a variable called role = current_user.role or smthng, so tht this fxn can be used in every cat.
#             flash("Access Denied", "danger")
#             return redirect("/homepage")

#         return view(*args, **kwargs)
#     return wrapper

# THE UPGRADE to the student_required: A Universal Role Checker!
def role_required(required_role):
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                flash("Please log in to access this page.", "warning")
                return redirect(url_for("login"))

            if current_user.role != required_role:
                flash("Access Denied: You do not have permission to view this page.", "danger")
                return redirect("/homepage")

            return view(*args, **kwargs)
        return wrapper
    return decorator

# HENCE REPLACE current_user.role ! = 'admin' to role_required('admin') and so on for the rest of the roles!


## would try to undertsand the workings later!!
# def parse_date(user_input):
#     """
#     Convert user input into a datetime object.
#     Supports:
#     - YYYY-MM-DD
#     - 26 Feb
#     - Feb 26
#     """
#     if not user_input:
#         return None

#     user_input = user_input.strip().title()

#     formats = [
#         "%Y-%m-%d",   # 2025-02-26
#         "%d %b %Y",   # 26 Feb 2025
#         "%b %d %Y",   # Feb 26 2025
#         "%d %b",      # 26 Feb
#         "%b %d"       # Feb 26
#     ]

#     for fmt in formats:
#         try:
#             # If year is missing → assume current year
#             if "%Y" not in fmt:
#                 user_input_with_year = f"{user_input} {datetime.now().year}"
#                 return datetime.strptime(user_input_with_year, fmt + " %Y")
#             else:
#                 return datetime.strptime(user_input, fmt)
#         except ValueError:
#             continue

#     return None

# def filter_by_joined_date(query, model, joined_after_input):
#     """
#     Applies joined_date filter to a SQLAlchemy query.
#     Keeps your route clean.
#     """
#     date_obj = parse_date(joined_after_input)

#     if date_obj:
#         return query.filter(model.joined_date > date_obj)

#     return query
