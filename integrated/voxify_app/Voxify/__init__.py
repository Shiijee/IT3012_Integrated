from flask import Flask
import mysql.connector
from mysql.connector import Error
import os

def get_db_connection():
    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="root",
            password="",
            database="evoting_db"
        )
        return connection
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None

def create_trusted_devices_table():
    """Create trusted_devices table if it doesn't exist"""
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        try:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS trusted_devices (
                    user_id INT PRIMARY KEY,
                    token VARCHAR(255) NOT NULL,
                    expiry DATETIME NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_user_token (user_id, token),
                    INDEX idx_expiry (expiry)
                )
            """)
            conn.commit()
            print("Trusted devices table ready")
        except Error as e:
            print(f"Error creating trusted_devices table: {e}")
        finally:
            cursor.close()
            conn.close()

def add_candidate_photo_column():
    """Add photo column to candidates table if it doesn't exist"""
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        try:
            cursor.execute("SHOW COLUMNS FROM candidates LIKE 'photo'")
            result = cursor.fetchone()
            
            if not result:
                cursor.execute("ALTER TABLE candidates ADD COLUMN photo VARCHAR(255) NULL DEFAULT NULL")
                conn.commit()
                print("Photo column added to candidates table")
            else:
                print("Photo column already exists in candidates table")
        except Error as e:
            print(f"Error adding photo column: {e}")
        finally:
            cursor.close()
            conn.close()

def create_app():
    app = Flask(__name__, static_folder=None)
    
                                            
    app.secret_key = '04a5b29e6c18f7f5035af7fa603b3fc1'

                           
    app.config['SESSION_PERMANENT'] = True
    app.config['PERMANENT_SESSION_LIFETIME'] = 3600          
    app.config['SESSION_COOKIE_SECURE'] = False                                        
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    app.config['SESSION_REFRESH_EACH_REQUEST'] = True
    app.config['SESSION_COOKIE_NAME'] = 'evoting_session'                       

                                       
    app.config['SMTP_SERVER'] = 'smtp.gmail.com'
    app.config['SMTP_PORT'] = 587
    app.config['SMTP_USERNAME'] = os.getenv('SMTP_USERNAME', 'voxify.otpsender@gmail.com')
    app.config['SMTP_PASSWORD'] = os.getenv('SMTP_PASSWORD', 'gfse pldo qfls izfy')

    from Voxify.Admin.routes import admin_bp
    from Voxify.Voter.routes import voter_bp
    from Voxify.Authentication.routes import auth_bp
    from Voxify.SuperAdmin.routes import superadmin_bp
    from Voxify.api import voxify_api

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(voter_bp, url_prefix="/voter")
    app.register_blueprint(superadmin_bp, url_prefix="/superadmin")
    app.register_blueprint(voxify_api)  # Integration API

    app.config["get_db_connection"] = get_db_connection

                                             
    with app.app_context():
        create_trusted_devices_table()
        add_candidate_photo_column()

    return app