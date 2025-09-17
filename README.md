# Employee Management System Backend

A comprehensive Django REST API backend for managing employees, attendance, leave requests, and payroll.

## Features

- **User Management**: Custom user model with role-based access (Admin, Manager, Employee)
- **Employee Profiles**: Department and employee profile management
- **Attendance Tracking**: Check-in/out functionality with time tracking
- **Leave Management**: Leave request submission and approval workflow
- **Payroll System**: Automated payroll generation and management
- **JWT Authentication**: Secure token-based authentication
- **Role-based Permissions**: Different access levels for different user roles

## Technology Stack

- **Framework**: Django 5.2.4 + Django REST Framework
- **Database**: PostgreSQL
- **Authentication**: JWT (djangorestframework-simplejwt)
- **API Documentation**: RESTful API design

## Installation & Setup

1. **Install Dependencies**
   ```bash
   pip install djangorestframework djangorestframework-simplejwt psycopg2-binary
   ```

2. **Configure PostgreSQL**
   - Update `projectname/settings.py` with your PostgreSQL credentials
   - Create database: `employee_management`

3. **Run Migrations**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

4. **Create Superuser**
   ```bash
   python manage.py createsuperuser
   ```

5. **Run Server**
   ```bash
   python manage.py runserver
   ```

## API Endpoints

### Authentication Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/users/register/` | Register new user |
| POST | `/api/users/login/` | Login and get JWT tokens |
| POST | `/api/users/refresh/` | Refresh JWT token |
| POST | `/api/users/logout/` | Logout and blacklist token |
| GET | `/api/users/me/` | Get current user profile |
| PUT | `/api/users/me/` | Update current user profile |

### Departments Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/departments/` | List all departments |
| POST | `/api/departments/` | Create department (Admin/Manager) |
| GET | `/api/departments/{id}/` | Get department details |
| PUT | `/api/departments/{id}/` | Update department (Admin/Manager) |
| DELETE | `/api/departments/{id}/` | Delete department (Admin/Manager) |

### Employees Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/employees/` | List all employees |
| POST | `/api/employees/` | Create employee profile (Admin/Manager) |
| GET | `/api/employees/{id}/` | Get employee details |
| PUT | `/api/employees/{id}/` | Update employee (Admin/Manager) |
| DELETE | `/api/employees/{id}/` | Delete employee (Admin/Manager) |
| GET | `/api/employees/my_profile/` | Get current user's employee profile |

### Attendance Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/attendance/` | List attendance records |
| POST | `/api/attendance/` | Create attendance record (Admin/Manager) |
| GET | `/api/attendance/{id}/` | Get attendance details |
| PUT | `/api/attendance/{id}/` | Update attendance (Admin/Manager) |
| DELETE | `/api/attendance/{id}/` | Delete attendance (Admin/Manager) |
| POST | `/api/attendance/mark_checkin/` | Mark check-in for current user |
| POST | `/api/attendance/mark_checkout/` | Mark check-out for current user |
| GET | `/api/attendance/my_attendance/` | Get current user's attendance |
| GET | `/api/attendance/today_status/` | Get today's attendance status |

### Leave Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/leave/` | List leave requests |
| POST | `/api/leave/` | Create leave request |
| GET | `/api/leave/{id}/` | Get leave request details |
| PUT | `/api/leave/{id}/` | Update leave request (own/pending only) |
| DELETE | `/api/leave/{id}/` | Delete leave request (own/pending only) |
| POST | `/api/leave/{id}/approve/` | Approve leave request (Admin/Manager) |
| POST | `/api/leave/{id}/reject/` | Reject leave request (Admin/Manager) |
| GET | `/api/leave/my_requests/` | Get current user's leave requests |
| GET | `/api/leave/pending_requests/` | Get pending requests (Admin/Manager) |
| GET | `/api/leave/leave_balance/` | Get current user's leave balance |

### Payroll Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/payroll/` | List payroll records |
| POST | `/api/payroll/` | Create payroll record (Admin/Manager) |
| GET | `/api/payroll/{id}/` | Get payroll details |
| PUT | `/api/payroll/{id}/` | Update payroll (Admin/Manager) |
| DELETE | `/api/payroll/{id}/` | Delete payroll (Admin/Manager) |
| POST | `/api/payroll/generate_payroll/` | Generate payroll (Admin/Manager) |
| GET | `/api/payroll/my_payroll/` | Get current user's payroll |
| GET | `/api/payroll/summary/` | Get payroll summary (Admin/Manager) |
| GET | `/api/payroll/statistics/` | Get payroll statistics (Admin/Manager) |

## User Roles & Permissions

### Admin
- Full access to all modules
- Manage users, employees, and departments
- Approve/reject leave requests
- Generate and manage payroll
- View all attendance records

### Manager
- View and manage employees
- Approve/reject leave requests
- View attendance records
- Generate and manage payroll
- Cannot create/delete users

### Employee
- Access own profile
- Mark own attendance (check-in/out)
- Submit leave requests
- View own payroll records
- View own attendance history

## Request/Response Examples

### User Registration
```bash
POST /api/users/register/
{
    "username": "john_doe",
    "email": "john@example.com",
    "password": "securepassword123",
    "password_confirm": "securepassword123",
    "first_name": "John",
    "last_name": "Doe",
    "role": "employee"
}
```

### Login
```bash
POST /api/users/login/
{
    "username": "john_doe",
    "password": "securepassword123"
}
```

### Mark Attendance
```bash
POST /api/attendance/mark_checkin/
{
    "notes": "Started work on time"
}
```

### Submit Leave Request
```bash
POST /api/leave/
{
    "leave_type": "vacation",
    "start_date": "2025-10-01",
    "end_date": "2025-10-05",
    "reason": "Family vacation"
}
```

### Generate Payroll
```bash
POST /api/payroll/generate_payroll/
{
    "month": 9,
    "year": 2025,
    "overtime_rate": 25.00,
    "tax_rate": 0.15
}
```

## Query Parameters

Most list endpoints support filtering:

- **Attendance**: `start_date`, `end_date`, `employee_id`, `department`
- **Leave**: `status`, `employee_id`, `department`, `start_date`, `end_date`, `leave_type`
- **Payroll**: `month`, `year`, `employee_id`, `department`
- **Employees**: `department`, `search`, `role`

Example:
```
GET /api/attendance/?start_date=2025-09-01&end_date=2025-09-30
```

## Error Handling

The API returns appropriate HTTP status codes:
- `200`: Success
- `201`: Created
- `400`: Bad Request
- `401`: Unauthorized
- `403`: Forbidden
- `404`: Not Found
- `500`: Internal Server Error

## Authentication

Include JWT token in headers:
```
Authorization: Bearer <access_token>
```

## Models Overview

- **User**: Custom user model with roles
- **Department**: Company departments
- **EmployeeProfile**: Extended employee information
- **Attendance**: Daily attendance records
- **LeaveRequest**: Leave requests with approval workflow
- **Payroll**: Monthly payroll records
- **PayrollSummary**: Monthly payroll summaries

## Future Enhancements

- Email notifications for leave approvals
- Advanced reporting and analytics
- File upload for employee documents
- Integration with external payroll services
- Mobile app API optimization
- Audit logging for sensitive operations