from flask import Flask
from application.database import db

app = None #defined the variable 

def create_app():
    app = Flask(__name__) # app is created
    app.debug=True
    
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inventory.sqlite3' # config loaded
    db.init_app(app) # database attached
    app.app_context().push() # context pushed
    return app

app = create_app()

from application.controllers import *

if __name__ == '__main__': # run this app only when invoked
    with app.app_context():
        db.create_all()
        admin_user = User.query.filter_by(role="admin").first()
        if not Admin:
            new_admin = User(email="admin@example.com", password="1234", role="admin")
            admin_user= Admin(full_name= "admin", user= new_admin)
            db.session.add(admin_user)
            db.session.commit()
    app.run(debug=True)

