# React Frontend Integration Guide

## Backend Setup (Django)

### 1. Install CORS Headers
```bash
pip install django-cors-headers
```

### 2. Backend Configuration
The backend is already configured with:
- CORS headers for React frontend (localhost:3000)
- JWT authentication
- REST API endpoints

### 3. Start Django Server
```bash
python manage.py migrate
python manage.py runserver
```
Backend will run on: http://localhost:8000

## Frontend Setup (React)

### 1. Create React App
```bash
npx create-react-app employee-management-frontend
cd employee-management-frontend
```

### 2. Install Required Packages
```bash
npm install axios
npm install @mui/material @emotion/react @emotion/styled  # For UI (optional)
npm install react-router-dom  # For routing
```

### 3. API Service Setup

Create `src/services/api.js`:

```javascript
import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api';

// Create axios instance
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add token to requests
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Handle token refresh
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;
      
      const refreshToken = localStorage.getItem('refresh_token');
      if (refreshToken) {
        try {
          const response = await axios.post(`${API_BASE_URL}/users/refresh/`, {
            refresh: refreshToken,
          });
          
          const { access } = response.data;
          localStorage.setItem('access_token', access);
          
          return api(originalRequest);
        } catch (refreshError) {
          localStorage.removeItem('access_token');
          localStorage.removeItem('refresh_token');
          window.location.href = '/login';
        }
      }
    }
    
    return Promise.reject(error);
  }
);

export default api;
```

### 4. Authentication Service

Create `src/services/auth.js`:

```javascript
import api from './api';

export const authService = {
  // Login
  async login(username, password) {
    try {
      const response = await api.post('/users/login/', {
        username,
        password,
      });
      
      const { access, refresh, user } = response.data;
      
      // Store tokens
      localStorage.setItem('access_token', access);
      localStorage.setItem('refresh_token', refresh);
      localStorage.setItem('user', JSON.stringify(user));
      
      return { success: true, user };
    } catch (error) {
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Login failed' 
      };
    }
  },

  // Register
  async register(userData) {
    try {
      const response = await api.post('/users/register/', userData);
      const { access, refresh, user } = response.data;
      
      localStorage.setItem('access_token', access);
      localStorage.setItem('refresh_token', refresh);
      localStorage.setItem('user', JSON.stringify(user));
      
      return { success: true, user };
    } catch (error) {
      return { 
        success: false, 
        error: error.response?.data || 'Registration failed' 
      };
    }
  },

  // Logout
  async logout() {
    try {
      const refreshToken = localStorage.getItem('refresh_token');
      if (refreshToken) {
        await api.post('/users/logout/', { refresh: refreshToken });
      }
    } catch (error) {
      console.error('Logout error:', error);
    } finally {
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      localStorage.removeItem('user');
    }
  },

  // Get current user
  getCurrentUser() {
    const user = localStorage.getItem('user');
    return user ? JSON.parse(user) : null;
  },

  // Check if authenticated
  isAuthenticated() {
    return !!localStorage.getItem('access_token');
  },
};
```

### 5. Employee Service

Create `src/services/employee.js`:

```javascript
import api from './api';

export const employeeService = {
  // Get all employees
  async getEmployees(params = {}) {
    try {
      const response = await api.get('/employees/', { params });
      return { success: true, data: response.data };
    } catch (error) {
      return { success: false, error: error.response?.data };
    }
  },

  // Get employee by ID
  async getEmployee(id) {
    try {
      const response = await api.get(`/employees/${id}/`);
      return { success: true, data: response.data };
    } catch (error) {
      return { success: false, error: error.response?.data };
    }
  },

  // Create employee
  async createEmployee(employeeData) {
    try {
      const response = await api.post('/employees/', employeeData);
      return { success: true, data: response.data };
    } catch (error) {
      return { success: false, error: error.response?.data };
    }
  },

  // Update employee
  async updateEmployee(id, employeeData) {
    try {
      const response = await api.put(`/employees/${id}/`, employeeData);
      return { success: true, data: response.data };
    } catch (error) {
      return { success: false, error: error.response?.data };
    }
  },

  // Delete employee
  async deleteEmployee(id) {
    try {
      await api.delete(`/employees/${id}/`);
      return { success: true };
    } catch (error) {
      return { success: false, error: error.response?.data };
    }
  },

  // Get departments
  async getDepartments() {
    try {
      const response = await api.get('/departments/');
      return { success: true, data: response.data };
    } catch (error) {
      return { success: false, error: error.response?.data };
    }
  },
};
```

### 6. Attendance Service

Create `src/services/attendance.js`:

```javascript
import api from './api';

export const attendanceService = {
  // Mark check-in
  async markCheckIn(notes = '') {
    try {
      const response = await api.post('/attendance/mark_checkin/', { notes });
      return { success: true, data: response.data };
    } catch (error) {
      return { success: false, error: error.response?.data };
    }
  },

  // Mark check-out
  async markCheckOut(notes = '') {
    try {
      const response = await api.post('/attendance/mark_checkout/', { notes });
      return { success: true, data: response.data };
    } catch (error) {
      return { success: false, error: error.response?.data };
    }
  },

  // Get today's status
  async getTodayStatus() {
    try {
      const response = await api.get('/attendance/today_status/');
      return { success: true, data: response.data };
    } catch (error) {
      return { success: false, error: error.response?.data };
    }
  },

  // Get my attendance
  async getMyAttendance(params = {}) {
    try {
      const response = await api.get('/attendance/my_attendance/', { params });
      return { success: true, data: response.data };
    } catch (error) {
      return { success: false, error: error.response?.data };
    }
  },
};
```

### 7. Example React Components

#### Login Component (`src/components/Login.js`):

```javascript
import React, { useState } from 'react';
import { authService } from '../services/auth';

const Login = ({ onLogin }) => {
  const [formData, setFormData] = useState({
    username: '',
    password: '',
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value,
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    const result = await authService.login(formData.username, formData.password);
    
    if (result.success) {
      onLogin(result.user);
    } else {
      setError(result.error);
    }
    
    setLoading(false);
  };

  return (
    <div className="login-container">
      <h2>Login</h2>
      <form onSubmit={handleSubmit}>
        <div>
          <input
            type="text"
            name="username"
            placeholder="Username"
            value={formData.username}
            onChange={handleChange}
            required
          />
        </div>
        <div>
          <input
            type="password"
            name="password"
            placeholder="Password"
            value={formData.password}
            onChange={handleChange}
            required
          />
        </div>
        {error && <div className="error">{error}</div>}
        <button type="submit" disabled={loading}>
          {loading ? 'Logging in...' : 'Login'}
        </button>
      </form>
    </div>
  );
};

export default Login;
```

#### Attendance Component (`src/components/Attendance.js`):

```javascript
import React, { useState, useEffect } from 'react';
import { attendanceService } from '../services/attendance';

const Attendance = () => {
  const [todayStatus, setTodayStatus] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchTodayStatus();
  }, []);

  const fetchTodayStatus = async () => {
    const result = await attendanceService.getTodayStatus();
    if (result.success) {
      setTodayStatus(result.data);
    }
  };

  const handleCheckIn = async () => {
    setLoading(true);
    const result = await attendanceService.markCheckIn();
    if (result.success) {
      fetchTodayStatus();
    }
    setLoading(false);
  };

  const handleCheckOut = async () => {
    setLoading(true);
    const result = await attendanceService.markCheckOut();
    if (result.success) {
      fetchTodayStatus();
    }
    setLoading(false);
  };

  return (
    <div className="attendance-container">
      <h2>Attendance</h2>
      {todayStatus && (
        <div>
          <p>Today's Status:</p>
          <p>Checked In: {todayStatus.has_checked_in ? 'Yes' : 'No'}</p>
          <p>Checked Out: {todayStatus.has_checked_out ? 'Yes' : 'No'}</p>
          
          {todayStatus.attendance && (
            <div>
              <p>Check-in Time: {todayStatus.attendance.check_in}</p>
              {todayStatus.attendance.check_out && (
                <p>Check-out Time: {todayStatus.attendance.check_out}</p>
              )}
            </div>
          )}
        </div>
      )}
      
      <div>
        {!todayStatus?.has_checked_in ? (
          <button onClick={handleCheckIn} disabled={loading}>
            Check In
          </button>
        ) : !todayStatus?.has_checked_out ? (
          <button onClick={handleCheckOut} disabled={loading}>
            Check Out
          </button>
        ) : (
          <p>You have completed attendance for today</p>
        )}
      </div>
    </div>
  );
};

export default Attendance;
```

### 8. Main App Component

Update `src/App.js`:

```javascript
import React, { useState, useEffect } from 'react';
import Login from './components/Login';
import Attendance from './components/Attendance';
import { authService } from './services/auth';

function App() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Check if user is already logged in
    const currentUser = authService.getCurrentUser();
    if (currentUser && authService.isAuthenticated()) {
      setUser(currentUser);
    }
    setLoading(false);
  }, []);

  const handleLogin = (userData) => {
    setUser(userData);
  };

  const handleLogout = async () => {
    await authService.logout();
    setUser(null);
  };

  if (loading) {
    return <div>Loading...</div>;
  }

  return (
    <div className="App">
      {user ? (
        <div>
          <header>
            <h1>Employee Management System</h1>
            <div>
              Welcome, {user.first_name || user.username}!
              <button onClick={handleLogout}>Logout</button>
            </div>
          </header>
          <main>
            <Attendance />
            {/* Add more components here */}
          </main>
        </div>
      ) : (
        <Login onLogin={handleLogin} />
      )}
    </div>
  );
}

export default App;
```

## Quick Start Steps:

1. **Backend**: 
   ```bash
   pip install -r requirements.txt
   python manage.py migrate
   python manage.py runserver
   ```

2. **Frontend**:
   ```bash
   npx create-react-app employee-management-frontend
   cd employee-management-frontend
   npm install axios react-router-dom
   # Copy the service files and components above
   npm start
   ```

3. **Test Connection**:
   - Backend: http://localhost:8000
   - Frontend: http://localhost:3000
   - Try logging in with Django admin credentials

## Available API Endpoints:

- **Auth**: `/api/users/login/`, `/api/users/register/`, `/api/users/logout/`
- **Employees**: `/api/employees/`
- **Departments**: `/api/departments/`
- **Attendance**: `/api/attendance/`
- **Leave**: `/api/leave/`
- **Payroll**: `/api/payroll/`

This setup provides a complete integration between your Django backend and React frontend with proper authentication and API communication.