from flask import Flask
from application.database import db
from flask_login import LoginManager #UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash #SECURITY FOR ADMIN
# 1 Initializing LoginManager GLOBALLY (so it can be used by the loader below)
login_manager = LoginManager()

app = None #defined the variable 

def create_app():
    app = Flask(__name__) # app is created
    app.debug=True
    
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inventory.sqlite3' # config loaded
    app.config['SECRET_KEY']= '8f42a7305491794b8b5f74c456b8500a'
    db.init_app(app) # database attached

    # 2. Connect LoginManger to the App
    login_manager.init_app(app)
    login_manager.login_view='login' # telling it where to redirect the unauthorized users

    app.app_context().push() # context pushed
    return app

app = create_app()

# 4. Import Models (MUST happen before the user_loader)
from application.models import *

# 5. This needs to be AFTER 'app' is created and models are imported
@login_manager.user_loader
def load_user(user_id):
    # This query grabs the fresh user data from the DB using the ID from the cookie
    return User.query.get(int(user_id))

from application.controllers import *

if __name__ == '__main__': # run this app only when invoked
    with app.app_context():
        db.create_all()
        admin_user = User.query.filter_by(role="admin").first()
        if not admin_user:
            new_admin = User(email="admin@example.com", password=generate_password_hash("1234"), role="admin")
            admin_user= Admin(full_name= "admin", user= new_admin)
            db.session.add(admin_user)
            db.session.commit()
    app.run(debug=True)

## why did we used it in the functions, and not here-> might be bcz we are using an @login_required tag
# 6. so that there was no snapshot of browser after logout
    # @app.after_request
    # def add_header(response):
    #     response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    #     response.headers['Pragma'] = 'no-cache'
    #     response.headers['Expires'] = '-1'
    #     return response