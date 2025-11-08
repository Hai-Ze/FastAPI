from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
import jwt
import datetime
import os
from dotenv import load_dotenv
from functools import wraps
from pymongo import MongoClient
from bson.objectid import ObjectId
import re

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'faceid-secret-key-change-in-production')
CORS(app, origins=["*"])  # Allow all origins for development

# MongoDB Configuration
MONGODB_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/faceid_attendance')
MONGODB_DB_NAME = os.getenv('MONGODB_DB_NAME', 'faceid_attendance')

# Global MongoDB client
mongodb_client = None

# For development, if MongoDB Atlas is not available, fall back to local storage
USE_MONGODB = True

# Try to connect to MongoDB, fall back to in-memory storage if not available
try:
    client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=2000)
    mongodb_client = client  # Set global reference
    client.admin.command('ping')  # Test connection
    db = client[MONGODB_DB_NAME]

    # Collections - matching user's database structure
    users_collection = db['student']     # Student users
    teachers_collection = db['teacher']  # Teacher users
    admins_collection = db['admin']      # Admin users
    classes_collection = db['classes']   # Classes data
    attendance_collection = db['attendance']  # Attendance records

    print("Connected to MongoDB successfully")
    USE_MONGODB = True
except Exception as e:
    print(f"MongoDB connection failed: {e}")
    print("Using in-memory storage for development")
    USE_MONGODB = False

    # Fallback to in-memory storage
    users_collection = []      # student collection
    teachers_collection = []   # teacher collection
    admins_collection = []     # admin collection
    classes_collection = []    # classes collection
    attendance_collection = [] # attendance collection

def init_db():
    """Initialize database with demo data"""
    if USE_MONGODB:
        # MongoDB initialization
        # Initialize collections if empty
        if admins_collection.count_documents({}) == 0:
            # Demo admin
            admin_user = {
                'user_id': 'AD001',
                'password': generate_password_hash('admin123'),
                'full_name': 'Admin User',
                'email': 'admin@faceid.com',
                'role': 'admin',
                'created_at': datetime.datetime.now(),
                'is_active': True
            }
            admins_collection.insert_one(admin_user)

        if teachers_collection.count_documents({}) == 0:
            # Demo instructor
            teacher_user = {
                'user_id': 'GV001',
                'password': generate_password_hash('teacher123'),
                'full_name': 'Nguyen Van A',
                'email': 'nguyenvana@faceid.com',
                'role': 'instructor',
                'created_at': datetime.datetime.now(),
                'is_active': True
            }
            teachers_collection.insert_one(teacher_user)

        if users_collection.count_documents({}) == 0:
            # Demo students
            demo_students = [
                {
                    'user_id': 'SV001',
                    'password': generate_password_hash('student123'),
                    'full_name': 'Sinh Vien B',
                    'email': 'sinhvienb@faceid.com',
                    'role': 'student',
                    'created_at': datetime.datetime.now(),
                    'is_active': True
                },
                {
                    'user_id': 'SV002',
                    'password': generate_password_hash('student123'),
                    'full_name': 'Sinh Vien C',
                    'email': 'sinhvienc@faceid.com',
                    'role': 'student',
                    'created_at': datetime.datetime.now(),
                    'is_active': True
                }
            ]
            users_collection.insert_many(demo_students)

        # Check if classes collection is empty
        if classes_collection.count_documents({}) == 0:
            # Demo classes
            demo_classes = [
                {
                    'name': 'Lap Trinh Python',
                    'subject': 'CS101',
                    'instructor_id': 'GV001',
                    'instructor_name': 'Nguyen Van A',
                    'start_time': '2024-01-15T08:00:00',
                    'end_time': '2024-01-15T10:00:00',
                    'room': 'Phong A101',
                    'description': 'Lop Python co ban',
                    'student_ids': ['SV001', 'SV002'],
                    'student_count': 2,
                    'attendance_count': 0,
                    'status': 'active',
                    'created_at': datetime.datetime.now()
                },
                {
                    'name': 'Toan Cao Cap',
                    'subject': 'MATH201',
                    'instructor_id': 'GV001',
                    'instructor_name': 'Nguyen Van A',
                    'start_time': '2024-01-15T10:30:00',
                    'end_time': '2024-01-15T12:30:00',
                    'room': 'Phong B202',
                    'description': 'Lop Toan chuyen de',
                    'student_ids': ['SV001', 'SV002'],
                    'student_count': 2,
                    'attendance_count': 0,
                    'status': 'active',
                    'created_at': datetime.datetime.now()
                }
            ]
            classes_collection.insert_many(demo_classes)

        print("MongoDB initialized with demo data")
    else:
        # In-memory storage initialization
        if len(admins_collection) == 0:
            admins_collection.extend([
                {
                    '_id': '1',
                    'user_id': 'AD001',
                    'password': generate_password_hash('admin123'),
                    'full_name': 'Admin User',
                    'email': 'admin@faceid.com',
                    'role': 'admin',
                    'created_at': datetime.datetime.now(),
                    'is_active': True
                }
            ])

        if len(teachers_collection) == 0:
            teachers_collection.extend([
                {
                    '_id': '2',
                    'user_id': 'GV001',
                    'password': generate_password_hash('teacher123'),
                    'full_name': 'Nguyen Van A',
                    'email': 'nguyenvana@faceid.com',
                    'role': 'instructor',
                    'created_at': datetime.datetime.now(),
                    'is_active': True
                }
            ])

        if len(users_collection) == 0:
            users_collection.extend([
                {
                    '_id': '3',
                    'user_id': 'SV001',
                    'password': generate_password_hash('student123'),
                    'full_name': 'Sinh Vien B',
                    'email': 'sinhvienb@faceid.com',
                    'role': 'student',
                    'created_at': datetime.datetime.now(),
                    'is_active': True
                },
                {
                    '_id': '4',
                    'user_id': 'SV002',
                    'password': generate_password_hash('student123'),
                    'full_name': 'Sinh Vien C',
                    'email': 'sinhvienc@faceid.com',
                    'role': 'student',
                    'created_at': datetime.datetime.now(),
                    'is_active': True
                }
            ])

        if len(classes_collection) == 0:
            classes_collection.extend([
                {
                    '_id': '1',
                    'name': 'Lap Trinh Python',
                    'subject': 'CS101',
                    'instructor_id': 'GV001',
                    'instructor_name': 'Nguyen Van A',
                    'start_time': '2024-01-15T08:00:00',
                    'end_time': '2024-01-15T10:00:00',
                    'room': 'Phong A101',
                    'description': 'Lop Python co ban',
                    'student_ids': ['SV001', 'SV002'],
                    'student_count': 2,
                    'attendance_count': 0,
                    'status': 'active',
                    'created_at': datetime.datetime.now()
                },
                {
                    '_id': '2',
                    'name': 'Toan Cao Cap',
                    'subject': 'MATH201',
                    'instructor_id': 'GV001',
                    'instructor_name': 'Nguyen Van A',
                    'start_time': '2024-01-15T10:30:00',
                    'end_time': '2024-01-15T12:30:00',
                    'room': 'Phong B202',
                    'description': 'Lop Toan chuyen de',
                    'student_ids': ['SV001', 'SV002'],
                    'student_count': 2,
                    'attendance_count': 0,
                    'status': 'active',
                    'created_at': datetime.datetime.now()
                }
            ])

        print("In-memory storage initialized with demo data")

# Helper functions for database operations
def find_user(user_id, role):
    """Find user by user_id and role from appropriate collection"""
    if USE_MONGODB:
        if role == 'student':
            collection = users_collection  # student collection
        elif role == 'instructor':
            collection = teachers_collection  # teacher collection
        elif role == 'admin':
            collection = admins_collection  # admin collection
        else:
            return None

        return collection.find_one({'user_id': user_id, 'role': role, 'is_active': True})
    else:
        # Search in appropriate in-memory collection
        if role == 'student':
            collection = users_collection  # student collection
        elif role == 'instructor':
            collection = teachers_collection  # teacher collection
        elif role == 'admin':
            collection = admins_collection  # admin collection
        else:
            return None

        for user in collection:
            if user.get('user_id') == user_id and user.get('role') == role and user.get('is_active', True):
                return user
        return None

def find_user_by_id(user_id):
    """Find user by user_id only - search all collections"""
    if USE_MONGODB:
        # Search in all collections
        for collection in [users_collection, teachers_collection, admins_collection]:
            user = collection.find_one({'user_id': user_id, 'is_active': True})
            if user:
                return user
        return None
    else:
        # Search in all in-memory collections
        for collection in [users_collection, teachers_collection, admins_collection]:
            for user in collection:
                if user.get('user_id') == user_id and user.get('is_active', True):
                    return user
        return None

def get_all_active_users():
    """Get all active users from all collections"""
    if USE_MONGODB:
        all_users = []
        # Get users from all collections
        for collection in [users_collection, teachers_collection, admins_collection]:
            all_users.extend(list(collection.find({'is_active': True})))
        return all_users
    else:
        all_users = []
        # Get users from all in-memory collections
        for collection in [users_collection, teachers_collection, admins_collection]:
            all_users.extend([user for user in collection if user.get('is_active', True)])
        return all_users

def get_all_active_classes():
    """Get all active classes"""
    if USE_MONGODB:
        return list(classes_collection.find({'status': 'active'}))
    else:
        return [cls for cls in classes_collection if cls.get('status') == 'active']

def get_class_by_id(class_id):
    """Get class by ID"""
    if USE_MONGODB:
        try:
            return classes_collection.find_one({'_id': ObjectId(class_id)})
        except:
            return None
    else:
        for cls in classes_collection:
            if str(cls.get('_id')) == class_id:
                return cls
        return None

def create_user(user_data):
    """Create a new user in appropriate collection"""
    if USE_MONGODB:
        role = user_data.get('role', 'student')
        if role == 'student':
            collection = users_collection  # student collection
        elif role == 'instructor':
            collection = teachers_collection  # teacher collection
        elif role == 'admin':
            collection = admins_collection  # admin collection
        else:
            collection = users_collection  # default to student collection

        result = collection.insert_one(user_data)
        return str(result.inserted_id)
    else:
        user_data['_id'] = str(len(users_collection) + 1)
        users_collection.append(user_data)
        return user_data['_id']

def create_attendance(attendance_data):
    """Create attendance record"""
    if USE_MONGODB:
        result = attendance_collection.insert_one(attendance_data)
        return str(result.inserted_id)
    else:
        attendance_data['_id'] = str(len(attendance_collection) + 1)
        attendance_collection.append(attendance_data)
        return attendance_data['_id']

def update_class_attendance_count(class_id):
    """Update attendance count for a class"""
    if USE_MONGODB:
        try:
            classes_collection.update_one(
                {'_id': ObjectId(class_id)},
                {'$inc': {'attendance_count': 1}}
            )
        except:
            pass
    else:
        for cls in classes_collection:
            if str(cls.get('_id')) == class_id:
                cls['attendance_count'] = cls.get('attendance_count', 0) + 1
                break

def find_attendance(class_id, student_id, date):
    """Find existing attendance record"""
    if USE_MONGODB:
        try:
            return attendance_collection.find_one({
                'class_id': ObjectId(class_id),
                'student_id': student_id,
                'date': date
            })
        except:
            return None
    else:
        for record in attendance_collection:
            if (str(record.get('class_id')) == class_id and
                record.get('student_id') == student_id and
                record.get('date') == date):
                return record
        return None

def get_attendance_by_class(class_id):
    """Get all attendance records for a class"""
    if USE_MONGODB:
        try:
            return attendance_collection.find({'class_id': ObjectId(class_id)}).sort('timestamp', -1)
        except:
            return []
    else:
        records = []
        for record in attendance_collection:
            if str(record.get('class_id')) == class_id:
                records.append(record)
        # Sort by timestamp (newest first) - simple reverse sort for in-memory
        records.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
        return records

# Initialize database
init_db()

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            try:
                token = auth_header.split(" ")[1]  # Bearer <token>
            except IndexError:
                return jsonify({'message': 'Bearer token malformed'}), 401

        if not token:
            return jsonify({'message': 'Token is missing!'}), 401

        try:
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=["HS256"])
            current_user = data['user_id']
            user_role = data['role']
        except:
            return jsonify({'message': 'Token is invalid!'}), 401

        return f(current_user, user_role, *args, **kwargs)

    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            try:
                token = auth_header.split(" ")[1]  # Bearer <token>
            except IndexError:
                return jsonify({'message': 'Bearer token malformed'}), 401

        if not token:
            return jsonify({'message': 'Token is missing!'}), 401

        try:
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=["HS256"])
            current_user = data['user_id']
            user_role = data['role']
        except:
            return jsonify({'message': 'Token is invalid!'}), 401

        # Check if user is admin
        if user_role != 'admin':
            return jsonify({'message': 'Admin access required!'}), 403

        return f(current_user, user_role, *args, **kwargs)

    return decorated

@app.route('/')
def index():
    return jsonify({'message': 'FaceID Attendance API with MongoDB is running!'})

@app.route('/auth/login', methods=['POST'])
def login():
    data = request.get_json()

    if not data or not data.get('user_id') or not data.get('password'):
        return jsonify({'success': False, 'message': 'User ID and password are required'}), 400

    user_id = data['user_id'].strip().upper()  # Convert to uppercase and strip spaces
    password = data['password']
    role = data.get('role', 'student')

    # Validate user ID format based on role
    if role == 'admin' and not user_id.startswith('AD'):
        return jsonify({'success': False, 'message': 'Admin ID must start with AD'}), 400
    elif role == 'instructor' and not user_id.startswith('GV'):
        return jsonify({'success': False, 'message': 'Instructor ID must start with GV'}), 400
    elif role == 'student' and not user_id.startswith('SV'):
        return jsonify({'success': False, 'message': 'Student ID must start with SV'}), 400

    # Find user using helper function
    user = find_user(user_id, role)

    if user and check_password_hash(user['password'], password):
        token = jwt.encode({
            'user_id': user['user_id'],
            'role': user['role'],
            'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24)
        }, app.config['SECRET_KEY'], algorithm="HS256")

        return jsonify({
            'success': True,
            'message': 'Login successful',
            'access_token': token,
            'user': {
                'id': str(user['_id']),
                'user_id': user['user_id'],
                'fullName': user['full_name'],
                'email': user['email'],
                'role': user['role'],
                'createdAt': user['created_at'].isoformat() if 'created_at' in user else datetime.datetime.now().isoformat()
            }
        })
    else:
        return jsonify({'success': False, 'message': 'Invalid User ID, password, or role'}), 401

@app.route('/auth/me', methods=['GET'])
@token_required
def get_current_user(current_user_id, user_role):
    user = find_user_by_id(current_user_id)

    if user:
        user_data = {
            'id': str(user['_id']),
            'user_id': user['user_id'],
            'fullName': user['full_name'],
            'email': user['email'],
            'role': user['role'],
            'createdAt': user['created_at'].isoformat() if 'created_at' in user else datetime.datetime.now().isoformat()
        }
        return jsonify({'success': True, 'user': user_data})
    else:
        return jsonify({'success': False, 'message': 'User not found'}), 404

@app.route('/users', methods=['GET'])
@token_required
def get_all_users_endpoint(current_user_id, user_role):
    if user_role != 'admin':
        return jsonify({'success': False, 'message': 'Admin access required'}), 403

    users = get_all_active_users()
    users_list = []

    for user in users:
        users_list.append({
            'id': str(user['_id']),
            'user_id': user['user_id'],
            'full_name': user['full_name'],
            'email': user['email'],
            'role': user['role'],
            'created_at': user['created_at'].isoformat() if 'created_at' in user else datetime.datetime.now().isoformat()
        })

    return jsonify({'success': True, 'data': users_list})

@app.route('/users', methods=['POST'])
@token_required
def create_user(current_user_id, user_role):
    if user_role != 'admin':
        return jsonify({'success': False, 'message': 'Admin access required'}), 403

    data = request.get_json()
    required_fields = ['user_id', 'password', 'fullName', 'email', 'role']

    if not data or not all(field in data for field in required_fields):
        return jsonify({'success': False, 'message': 'Missing required fields'}), 400

    # Validate user ID format
    user_id = data['user_id'].strip().upper()
    role = data['role']

    if role == 'admin' and not user_id.startswith('AD'):
        return jsonify({'success': False, 'message': 'Admin ID must start with AD'}), 400
    elif role == 'instructor' and not user_id.startswith('GV'):
        return jsonify({'success': False, 'message': 'Instructor ID must start with GV'}), 400
    elif role == 'student' and not user_id.startswith('SV'):
        return jsonify({'success': False, 'message': 'Student ID must start with SV'}), 400

    # Check if user ID already exists
    if find_user_by_id(user_id):
        return jsonify({'success': False, 'message': f'User ID {user_id} already exists'}), 400

    try:
        new_user = {
            'user_id': user_id,
            'password': generate_password_hash(data['password']),
            'full_name': data['fullName'],
            'email': data['email'],
            'role': role,
            'created_at': datetime.datetime.now(),
            'is_active': True
        }

        user_id_result = create_user(new_user)
        return jsonify({'success': True, 'message': 'User created successfully', 'id': user_id_result})
    except Exception as e:
        return jsonify({'success': False, 'message': f'User creation failed: {str(e)}'}), 400

@app.route('/classes', methods=['GET'])
@token_required
def get_all_classes_endpoint(current_user_id, user_role):
    classes = get_all_active_classes()
    classes_list = []

    for cls in classes:
        # Get instructor name
        instructor = find_user_by_id(cls['instructor_id'])
        instructor_name = instructor['full_name'] if instructor else 'Unknown'

        classes_list.append({
            'id': str(cls['_id']),
            'name': cls['name'],
            'subject': cls['subject'],
            'instructor_id': cls['instructor_id'],
            'instructor_name': instructor_name,
            'startTime': cls['start_time'],
            'endTime': cls['end_time'],
            'room': cls['room'],
            'description': cls['description'],
            'studentCount': len(cls.get('student_ids', [])),
            'attendanceCount': cls.get('attendance_count', 0),
            'status': cls['status']
        })

    return jsonify({'success': True, 'data': classes_list})

@app.route('/attendance/<class_id>', methods=['POST'])
@token_required
def mark_attendance(current_user_id, user_role, class_id):
    if user_role != 'student':
        return jsonify({'success': False, 'message': 'Only students can mark attendance'}), 403

    # Check if class exists
    class_data = get_class_by_id(class_id)
    if not class_data:
        return jsonify({'success': False, 'message': 'Class not found'}), 404

    # Check if student is enrolled in this class
    if current_user_id not in class_data.get('student_ids', []):
        return jsonify({'success': False, 'message': 'Student not enrolled in this class'}), 403

    # Check if attendance already marked for today
    today = datetime.datetime.now().strftime('%Y-%m-%d')
    existing_attendance = find_attendance(class_id, current_user_id, today)

    if existing_attendance:
        return jsonify({'success': False, 'message': 'Attendance already marked for today'}), 400

    data = request.get_json()

    try:
        new_attendance = {
            'class_id': ObjectId(class_id),
            'student_id': current_user_id,
            'timestamp': data.get('timestamp', datetime.datetime.now().isoformat()),
            'date': today,
            'status': data.get('status', 'present'),
            'method': data.get('method', 'faceid'),
            'location': data.get('location'),
            'verification_data': data.get('verificationData'),
            'created_at': datetime.datetime.now()
        }

        result = create_attendance(new_attendance)

        # Update attendance count in class
        update_class_attendance_count(class_id)

        return jsonify({'success': True, 'message': 'Attendance marked successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': f'Failed to mark attendance: {str(e)}'}), 400

@app.route('/attendance/<class_id>', methods=['GET'])
@token_required
def get_attendance(current_user_id, user_role, class_id):
    # Check if class exists and user has access
    class_data = get_class_by_id(class_id)
    if not class_data:
        return jsonify({'success': False, 'message': 'Class not found'}), 404

    if user_role == 'admin':
        pass  # Admin can see all attendance
    elif user_role == 'instructor' and class_data['instructor_id'] != current_user_id:
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    elif user_role == 'student' and current_user_id not in class_data.get('student_ids', []):
        return jsonify({'success': False, 'message': 'Access denied'}), 403

    # Get attendance records
    attendance_records = get_attendance_by_class(class_id)

    attendance_list = []
    for record in attendance_records:
        student = find_user_by_id(record['student_id'])

        attendance_list.append({
            'id': str(record['_id']),
            'classId': str(record['class_id']),
            'studentId': record['student_id'],
            'timestamp': record['timestamp'],
            'date': record['date'],
            'status': record['status'],
            'method': record['method'],
            'location': record.get('location'),
            'verificationData': record.get('verification_data'),
            'studentName': student['full_name'] if student else 'Unknown',
            'studentEmail': student['email'] if student else 'Unknown'
        })

    return jsonify({'success': True, 'data': attendance_list})

@app.route('/demo/accounts', methods=['GET'])
def get_demo_accounts():
    """Get demo accounts for testing"""
    demo_users = get_all_active_users()
    accounts = []

    for user in demo_users:
        accounts.append({
            'user_id': user['user_id'],
            'password': 'user123' if user['role'] != 'admin' else 'admin123',
            'role': user['role'],
            'full_name': user['full_name']
        })

    return jsonify({'success': True, 'data': accounts})

@app.route('/admin/test-mongodb', methods=['GET'])
def test_mongodb_connection():
    """Test MongoDB connection and create demo data"""
    try:
        # Use the existing global MongoDB client and collections
        if not USE_MONGODB:
            return {
                "message": "Using in-memory storage only",
                "mongodb_connected": False,
                "success": True,
                "using_fallback": True
            }

        # Test connection using existing client
        if mongodb_client:
            mongodb_client.admin.command('ping')

            # Count documents in each collection
            admins_count = admins_collection.count_documents({})
            teachers_count = teachers_collection.count_documents({})
            users_count = users_collection.count_documents({})
            classes_count = classes_collection.count_documents({})
            attendance_count = attendance_collection.count_documents({})

            # Create test data in admin collection
            test_admin = {
                'user_id': 'AD_TEST_001',
                'password': generate_password_hash('test123'),
                'full_name': 'Test Admin User',
                'email': 'testadmin@faceid.com',
                'role': 'admin',
                'created_at': datetime.datetime.now(),
                'is_active': True,
                'test_timestamp': datetime.datetime.now().isoformat()
            }

            # Check if test admin exists
            existing = admins_collection.find_one({'user_id': 'AD_TEST_001'})
            if existing:
                admins_collection.update_one(
                    {'user_id': 'AD_TEST_001'},
                    {'$set': {'test_timestamp': datetime.datetime.now().isoformat()}}
                )
                message = "MongoDB connected! Updated existing test admin data."
            else:
                admins_collection.insert_one(test_admin)
                message = "MongoDB connected! Created new test admin data."

            return {
                "message": message,
                "mongodb_connected": True,
                "success": True,
                "using_fallback": False,
                "collections": {
                    "admins": admins_count,
                    "teachers": teachers_count,
                    "students": users_count,
                    "classes": classes_count,
                    "attendance": attendance_count
                }
            }

        else:
            return {
                "message": "MongoDB client not initialized",
                "mongodb_connected": False,
                "success": False,
                "using_fallback": True
            }

    except Exception as e:
        return {
            "message": f"MongoDB connection failed: {str(e)}, full error: {str(e)}",
            "mongodb_connected": False,
            "success": False,
            "using_fallback": True
        }

@app.route('/admin/collections', methods=['GET'])
def list_collections():
    """List all collections and their data"""
    try:
        client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
        db = client[MONGODB_DB_NAME]

        collections = ['admin', 'teacher', 'student', 'classes', 'attendance']
        all_data = {}

        for collection_name in collections:
            collection = db[collection_name]
            documents = list(collection.find({}))

            # Convert ObjectId to string for JSON serialization
            for doc in documents:
                if '_id' in doc:
                    doc['_id'] = str(doc['_id'])
                if 'created_at' in doc and hasattr(doc['created_at'], 'isoformat'):
                    doc['created_at'] = doc['created_at'].isoformat()

            all_data[collection_name] = {
                'count': len(documents),
                'data': documents[:5]  # Return first 5 documents only
            }

        client.close()

        return jsonify({
            'success': True,
            'database': MONGODB_DB_NAME,
            'collections': all_data
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Failed to list collections: {str(e)}'
        }), 500

@app.route('/admin/create-account', methods=['POST'])
@admin_required
def create_account(current_user, user_role):
    """Create new user account (admin only)"""
    data = request.get_json()

    # Validate required fields
    required_fields = ['user_id', 'full_name', 'email', 'password', 'role']
    if not all(field in data for field in required_fields):
        return jsonify({
            'success': False,
            'message': 'Missing required fields: user_id, full_name, email, password, role'
        }), 400

    user_id = data['user_id']
    full_name = data['full_name']
    email = data['email']
    password = data['password']
    role = data['role']

    # Validate role
    if role not in ['student', 'instructor', 'admin']:
        return jsonify({
            'success': False,
            'message': 'Invalid role. Must be: student, instructor, or admin'
        }), 400

    # Check if user_id already exists
    existing_user = find_user(user_id, role)
    if existing_user:
        return jsonify({
            'success': False,
            'message': f'User with ID {user_id} already exists for role {role}'
        }), 400

    try:
        # Create new user
        new_user = {
            'user_id': user_id,
            'full_name': full_name,
            'email': email,
            'password': generate_password_hash(password),
            'role': role,
            'created_at': datetime.datetime.now(),
            'updated_at': datetime.datetime.now(),
            'is_active': True
        }

        if USE_MONGODB:
            # Save to MongoDB
            if role == 'student':
                collection = users_collection  # student collection
            elif role == 'instructor':
                collection = teachers_collection  # teacher collection
            elif role == 'admin':
                collection = admins_collection  # admin collection

            collection.insert_one(new_user)

            # Convert ObjectId to string for response
            new_user.pop('_id', None)  # Remove MongoDB _id from response

            return jsonify({
                'success': True,
                'message': f'Successfully created new {role} account with ID {user_id}',
                'data': {
                    'user_id': new_user['user_id'],
                    'full_name': new_user['full_name'],
                    'email': new_user['email'],
                    'role': new_user['role'],
                    'created_at': new_user['created_at'].isoformat(),
                    'is_active': new_user['is_active']
                }
            })
        else:
            # Save to in-memory storage
            if role == 'student':
                users_collection.append(new_user)
            elif role == 'instructor':
                teachers_collection.append(new_user)
            elif role == 'admin':
                admins_collection.append(new_user)

            return jsonify({
                'success': True,
                'message': f'Successfully created new {role} account with ID {user_id}',
                'data': {
                    'user_id': new_user['user_id'],
                    'full_name': new_user['full_name'],
                    'email': new_user['email'],
                    'role': new_user['role'],
                    'created_at': new_user['created_at'].isoformat(),
                    'is_active': new_user['is_active']
                }
            })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error creating account: {str(e)}'
        }), 500

if __name__ == '__main__':
    print("Starting Flask API Server with MongoDB...")
    print("Server will be available at: http://127.0.0.1:8000")
    print("Demo accounts:")
    print("- Admin: AD001 / admin123")
    print("- Instructor: GV001 / teacher123")
    print("- Student: SV001 / student123")
    print("- Student: SV002 / student123")
    app.run(host='127.0.0.1', port=8000, debug=True)