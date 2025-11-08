# FaceID Attendance FastAPI Backend

## Cài đặt

1. **Cài đặt Python 3.8+**
   ```bash
   python --version
   ```

2. **Tạo virtual environment**
   ```bash
   python -m venv venv

   # Windows
   venv\Scripts\activate

   # macOS/Linux
   source venv/bin/activate
   ```

3. **Cài đặt dependencies**
   ```bash
   pip install -r requirements.txt
   ```

## Chạy server

```bash
python main.py
```

Server sẽ chạy tại: `http://127.0.0.1:8000`

## API Documentation

- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`

## Endpoints chính

### Authentication
- `POST /auth/login` - Đăng nhập
- `GET /auth/me` - Lấy thông tin user hiện tại

### User Management (Admin only)
- `GET /users` - Lấy danh sách users
- `POST /users` - Tạo user mới
- `PUT /users/{user_id}` - Cập nhật user
- `DELETE /users/{user_id}` - Xóa user

### Class Management
- `GET /classes` - Lấy danh sách lớp học
- `POST /classes` - Tạo lớp học mới
- `PUT /classes/{class_id}` - Cập nhật lớp học
- `DELETE /classes/{class_id}` - Xóa lớp học

### Attendance
- `POST /attendance/{class_id}` - Điểm danh
- `GET /attendance/{class_id}` - Lấy danh sách điểm danh

## Tài khoản demo

- **Admin:** `admin` / `admin123`
- **Student:** `user` / `user123`
- **Instructor:** `instructor` / `instructor123`

## Database

- **SQLite** database: `attendance.db`
- **Tự động tạo** khi server khởi động
- **Demo data** được tự động tạo

## Response Format

Tất cả responses có định dạng:
```json
{
  "success": true,
  "data": [...],
  "message": "Success message"
}
```

## Kết nối với Flutter

1. **Cập nhật base URL** trong Flutter:
   ```dart
   static const String baseUrl = 'http://127.0.0.1:8000';
   ```

2. **Chạy Flutter app:**
   ```bash
   flutter run
   ```

## Security

- **JWT Authentication**
- **Password hashing** với SHA-256
- **Role-based access control**