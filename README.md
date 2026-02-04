# Complaint ERP System (Enterprise Edition)

A fully-featured ERP solution for complaint ticket raising and clearance, featuring an SRM University-inspired theme and advanced tracking capabilities.

## Features
### Core System
- **Roles**: Admin, User, Department.
- **Theme**: Professional White & Blue (SRM Style).
- **Authentication**: Secure Login/Logout.

### Advanced Features
- **Priority Levels**: Mark tickets as High, Medium, or Low.
- **Activity Timeline**: Full audit trail of all actions on a ticket.
- **In-App Messaging**: Real-time chat between Users and Departments.
- **Search & Filtering**: Admin can filter tickets by Status, Priority, or ID.
- **Notifications**: Alerts for new messages and status updates.

### Dashboards & Pages
- **Admin**:
  - `Analytics`: Visual charts and metrics.
  - `System Logs`: Global activity feed.
  - Management pages for Users, Depts, and Tickets.
- **User**:
  - `Raise Ticket`: With priority selection and media upload.
  - `History`: Track all requests.
  - `FAQ`: Help & Guidelines.
- **Department**:
  - `Active/History`: Ticket management.
  - `Reports`: Performance metrics.
  - `Ticket Details`: Conditional proof upload logic.

## Setup
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Running the App
1. Run the application:
   ```bash
   python app.py
   ```
2. Open your browser and go to `http://127.0.0.1:5000`.

## Default Credentials
- **Admin**:
  - Username: `admin`
  - Password: `admin123`
