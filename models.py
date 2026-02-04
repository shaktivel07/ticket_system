from extensions import db
from flask_login import UserMixin
from datetime import datetime

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(50), nullable=False) # 'admin', 'user', 'department'
    
    name = db.Column(db.String(150))
    designation = db.Column(db.String(150))
    phone = db.Column(db.String(20))
    office_number = db.Column(db.String(20))
    email = db.Column(db.String(150))

    # Relationships
    tickets_raised = db.relationship('Ticket', foreign_keys='Ticket.raised_by_id', backref='raiser', lazy=True)
    department_tickets = db.relationship('Ticket', foreign_keys='Ticket.assigned_dept_id', backref='department', lazy=True)

class Ticket(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(50), default='Not Started')
    priority = db.Column(db.String(20), default='Medium') # High, Medium, Low
    created_at = db.Column(db.DateTime, default=datetime.now)
    closed_at = db.Column(db.DateTime)
    
    complaint_media = db.Column(db.String(300))
    resolution_media = db.Column(db.String(300))

    raised_by_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    assigned_dept_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    messages = db.relationship('Message', backref='ticket', lazy=True, cascade="all, delete-orphan")
    logs = db.relationship('TicketLog', backref='ticket', lazy=True, cascade="all, delete-orphan")

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey('ticket.id'), nullable=False)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.now)
    
    sender = db.relationship('User', foreign_keys=[sender_id])

class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    message = db.Column(db.String(255), nullable=False)
    link = db.Column(db.String(255))
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.now)

class TicketLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey('ticket.id'), nullable=False)
    action = db.Column(db.String(100), nullable=False) # e.g., "Status Changed", "Message Sent"
    details = db.Column(db.String(255)) # e.g., "from Open to Closed"
    timestamp = db.Column(db.DateTime, default=datetime.now)
