import os
import csv
import io
from flask import Flask, render_template, redirect, url_for, request, flash, jsonify, make_response
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from flask_login import login_user, login_required, logout_user, current_user
from extensions import db, login_manager
from models import User, Ticket, Message, Notification, TicketLog
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key_here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///erp.db'
app.config['UPLOAD_FOLDER'] = 'static/uploads'

db.init_app(app)
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.context_processor
def inject_notifications():
    if current_user.is_authenticated:
        notifs = Notification.query.filter_by(user_id=current_user.id, is_read=False).order_by(Notification.created_at.desc()).all()
        return dict(notifications=notifs)
    return dict(notifications=[])

def log_activity(ticket_id, action, details=None):
    log = TicketLog(ticket_id=ticket_id, action=action, details=details)
    db.session.add(log)
    db.session.commit()

@app.route('/mark_notification_read/<int:id>')
@login_required
def mark_notification_read(id):
    notif = Notification.query.get_or_404(id)
    if notif.user_id == current_user.id:
        notif.is_read = True
        db.session.commit()
    return redirect(request.referrer)

# --- Main Routes ---
@app.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.role == 'admin': return redirect(url_for('admin_dashboard'))
        elif current_user.role == 'user': return redirect(url_for('user_dashboard'))
        elif current_user.role == 'department': return redirect(url_for('dept_dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            if user.role == 'admin': return redirect(url_for('admin_dashboard'))
            elif user.role == 'user': return redirect(url_for('user_dashboard'))
            elif user.role == 'department': return redirect(url_for('dept_dashboard'))
        else:
            flash('Invalid username or password')
    return render_template('login.html')

@app.route('/about')
@login_required
def about():
    return render_template('about.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# --- Admin Routes ---
@app.route('/admin')
@login_required
def admin_dashboard():
    if current_user.role != 'admin': return redirect(url_for('index'))
    user_count = User.query.filter_by(role='user').count()
    dept_count = User.query.filter_by(role='department').count()
    ticket_count = Ticket.query.count()
    return render_template('admin/dashboard.html', user_count=user_count, dept_count=dept_count, ticket_count=ticket_count)

@app.route('/admin/users')
@login_required
def admin_users():
    if current_user.role != 'admin': return redirect(url_for('index'))
    users = User.query.filter_by(role='user').all()
    return render_template('admin/manage_users.html', users=users)

@app.route('/admin/departments')
@login_required
def admin_depts():
    if current_user.role != 'admin': return redirect(url_for('index'))
    depts = User.query.filter_by(role='department').all()
    return render_template('admin/manage_depts.html', departments=depts)

@app.route('/admin/tickets')
@login_required
def admin_tickets():
    if current_user.role != 'admin': return redirect(url_for('index'))
    
    query = Ticket.query
    search_id = request.args.get('search_id')
    status_filter = request.args.get('status')
    priority_filter = request.args.get('priority')

    if search_id:
        query = query.filter_by(id=search_id)
    if status_filter:
        query = query.filter_by(status=status_filter)
    if priority_filter:
        query = query.filter_by(priority=priority_filter)
        
    tickets = query.order_by(Ticket.created_at.desc()).all()
    return render_template('admin/all_tickets.html', tickets=tickets)

@app.route('/admin/analytics')
@login_required
def admin_analytics():
    if current_user.role != 'admin': return redirect(url_for('index'))
    # Dummy data for now, or simple counts
    high_priority = Ticket.query.filter_by(priority='High').count()
    medium_priority = Ticket.query.filter_by(priority='Medium').count()
    low_priority = Ticket.query.filter_by(priority='Low').count()
    
    completed = Ticket.query.filter_by(status='Completed').count()
    ongoing = Ticket.query.filter_by(status='On Going').count()
    
    return render_template('admin/analytics.html', 
                           high=high_priority, med=medium_priority, low=low_priority,
                           completed=completed, ongoing=ongoing)

@app.route('/admin/export')
@login_required
def admin_export_tickets():
    if current_user.role != 'admin': return "Unauthorized", 403

    tickets = Ticket.query.all()
    
    # Create CSV in memory
    si = io.StringIO()
    cw = csv.writer(si)
    
    # Headers
    cw.writerow(['Ticket ID', 'Status', 'Priority', 'Description', 'Raiser', 'Department', 'Created At', 'Closed At'])
    
    # Data
    for t in tickets:
        cw.writerow([
            t.id,
            t.status,
            t.priority,
            t.description,
            t.raiser.name if t.raiser else 'Unknown',
            t.department.name if t.department else 'Unassigned',
            t.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            t.closed_at.strftime('%Y-%m-%d %H:%M:%S') if t.closed_at else 'N/A'
        ])
    
    output = make_response(si.getvalue())
    output.headers["Content-Disposition"] = "attachment; filename=tickets_report.csv"
    output.headers["Content-type"] = "text/csv"
    return output

@app.route('/admin/logs')
@login_required
def admin_logs():
    if current_user.role != 'admin': return redirect(url_for('index'))
    logs = TicketLog.query.order_by(TicketLog.timestamp.desc()).limit(50).all()
    return render_template('admin/system_logs.html', logs=logs)

@app.route('/create_user', methods=['POST'])
@login_required
def create_user():
    if current_user.role != 'admin': return redirect(url_for('index'))
    username = request.form.get('username')
    password = request.form.get('password')
    role = request.form.get('role')
    
    if User.query.filter_by(username=username).first():
        flash('Username already exists')
        return redirect(request.referrer)
        
    new_user = User(
        username=username,
        password=generate_password_hash(password),
        role=role,
        name=request.form.get('name'),
        designation=request.form.get('designation'),
        phone=request.form.get('phone'),
        office_number=request.form.get('office_number'),
        email=request.form.get('email')
    )
    db.session.add(new_user)
    db.session.commit()
    return redirect(request.referrer)

# --- User Routes ---
@app.route('/user')
@login_required
def user_dashboard():
    if current_user.role != 'user': return redirect(url_for('index'))
    recent_tickets = Ticket.query.filter_by(raised_by_id=current_user.id).order_by(Ticket.created_at.desc()).limit(5).all()
    return render_template('user/dashboard.html', recent_tickets=recent_tickets)

@app.route('/user/raise')
@login_required
def user_raise_ticket():
    if current_user.role != 'user': return redirect(url_for('index'))
    departments = User.query.filter_by(role='department').all()
    return render_template('user/raise_ticket.html', departments=departments)

@app.route('/user/history')
@login_required
def user_history():
    if current_user.role != 'user': return redirect(url_for('index'))
    tickets = Ticket.query.filter_by(raised_by_id=current_user.id).order_by(Ticket.created_at.desc()).all()
    return render_template('user/my_tickets.html', tickets=tickets)

@app.route('/user/faq')
@login_required
def user_faq():
    if current_user.role != 'user': return redirect(url_for('index'))
    return render_template('user/faq.html')

@app.route('/raise_ticket_api', methods=['POST'])
@login_required
def raise_ticket_api():
    if current_user.role != 'user': return redirect(url_for('index'))
    desc = request.form.get('description')
    dept_id = request.form.get('department_id')
    priority = request.form.get('priority')
    
    media_path = None
    if 'media' in request.files:
        file = request.files['media']
        if file.filename != '':
            filename = secure_filename(file.filename)
            media_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(media_path)
            media_path = 'uploads/' + filename 

    ticket = Ticket(
        description=desc,
        raised_by_id=current_user.id,
        assigned_dept_id=dept_id,
        complaint_media=media_path,
        priority=priority
    )
    db.session.add(ticket)
    db.session.commit()
    
    log_activity(ticket.id, "Ticket Created", f"Priority: {priority}")
    
    notify = Notification(user_id=dept_id, message=f"New {priority} Priority Ticket #{ticket.id}", link=url_for('ticket_details', id=ticket.id))
    db.session.add(notify)
    db.session.commit()
    
    return redirect(url_for('user_history'))

# --- Department Routes ---
@app.route('/department')
@login_required
def dept_dashboard():
    if current_user.role != 'department': return redirect(url_for('index'))
    active_count = Ticket.query.filter_by(assigned_dept_id=current_user.id).filter(Ticket.status != 'Completed').count()
    return render_template('dept/dashboard.html', active_count=active_count)

@app.route('/department/active')
@login_required
def dept_active():
    if current_user.role != 'department': return redirect(url_for('index'))
    tickets = Ticket.query.filter_by(assigned_dept_id=current_user.id).filter(Ticket.status != 'Completed').all()
    return render_template('dept/active_tickets.html', tickets=tickets)

@app.route('/department/history')
@login_required
def dept_history():
    if current_user.role != 'department': return redirect(url_for('index'))
    tickets = Ticket.query.filter_by(assigned_dept_id=current_user.id, status='Completed').all()
    return render_template('dept/history.html', tickets=tickets)

@app.route('/department/reports')
@login_required
def dept_reports():
    if current_user.role != 'department': return redirect(url_for('index'))
    # Simple report: tickets closed vs total assigned
    total_assigned = Ticket.query.filter_by(assigned_dept_id=current_user.id).count()
    total_closed = Ticket.query.filter_by(assigned_dept_id=current_user.id, status='Completed').count()
    return render_template('dept/reports.html', total=total_assigned, closed=total_closed)

# --- Shared Ticket Detail & Chat ---
@app.route('/ticket/<int:id>')
@login_required
def ticket_details(id):
    ticket = Ticket.query.get_or_404(id)
    if current_user.role == 'user' and ticket.raised_by_id != current_user.id: return "Unauthorized", 403
    if current_user.role == 'department' and ticket.assigned_dept_id != current_user.id: return "Unauthorized", 403
    
    logs = TicketLog.query.filter_by(ticket_id=ticket.id).order_by(TicketLog.timestamp.desc()).all()
    return render_template('ticket_details.html', ticket=ticket, logs=logs)

@app.route('/ticket/<int:id>/send_message', methods=['POST'])
@login_required
def send_message(id):
    ticket = Ticket.query.get_or_404(id)
    content = request.form.get('content')
    if content:
        msg = Message(ticket_id=ticket.id, sender_id=current_user.id, content=content)
        db.session.add(msg)
        
        recipient_id = ticket.assigned_dept_id if current_user.id == ticket.raised_by_id else ticket.raised_by_id
        notify = Notification(user_id=recipient_id, message=f"New message on Ticket #{ticket.id}", link=url_for('ticket_details', id=ticket.id))
        db.session.add(notify)
        
        # Log not needed for every message to avoid clutter, but 'Message Sent' action is fine
        # log_activity(ticket.id, "Message Sent", f"By {current_user.name}") 
        db.session.commit()
    return redirect(url_for('ticket_details', id=id))

@app.route('/ticket/<int:id>/update_status', methods=['POST'])
@login_required
def update_status(id):
    ticket = Ticket.query.get_or_404(id)
    if current_user.role != 'department': return "Unauthorized", 403
    
    old_status = ticket.status
    status = request.form.get('status')
    
    if status == 'Finished and Waiting':
        if 'proof' not in request.files or request.files['proof'].filename == '':
            if not ticket.resolution_media:
                flash('Upload Resolution Proof is required!')
                return redirect(url_for('ticket_details', id=id))

    ticket.status = status
    if 'proof' in request.files:
        file = request.files['proof']
        if file.filename != '':
            filename = secure_filename(file.filename)
            path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(path)
            ticket.resolution_media = 'uploads/' + filename
            log_activity(id, "Proof Uploaded", "Resolution evidence provided")
    
    if old_status != status:
        log_activity(id, "Status Change", f"From {old_status} to {status}")
        notify = Notification(user_id=ticket.raised_by_id, message=f"Ticket #{ticket.id} status: {ticket.status}", link=url_for('ticket_details', id=ticket.id))
        db.session.add(notify)
    
    db.session.commit()
    return redirect(url_for('ticket_details', id=id))

@app.route('/notifications')
@login_required
def notifications():
    user_notifs = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).all()
    return render_template('user/notifications.html', notifications=user_notifs)

@app.route('/notifications/mark_all_read')
@login_required
def mark_all_notifications_read():
    notifs = Notification.query.filter_by(user_id=current_user.id, is_read=False).all()
    for n in notifs:
        n.is_read = True
    db.session.commit()
    return redirect(url_for('notifications'))

@app.route('/ticket/<int:id>/verify_close', methods=['POST'])
@login_required
def verify_close(id):
    ticket = Ticket.query.get_or_404(id)
    if current_user.role != 'user': return "Unauthorized", 403
    
    ticket.status = 'Completed'
    ticket.closed_at = datetime.now()
    log_activity(id, "Ticket Closed", "Verified by User")
    db.session.commit()
    flash('Ticket verified and closed successfully')
    return redirect(url_for('ticket_details', id=id))

with app.app_context():
    db.create_all()
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', password=generate_password_hash('admin123'), role='admin', name='Admin')
        db.session.add(admin)
        db.session.commit()

if __name__ == '__main__':
    app.run(debug=True)
