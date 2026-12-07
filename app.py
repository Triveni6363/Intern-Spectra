from flask import Flask, render_template, request, redirect, url_for, flash, session, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'internspectra-secret-key-2026'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
db = SQLAlchemy(app)

# Ensure upload directories exist
os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'profile_photos'), exist_ok=True)
os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'internship_documents'), exist_ok=True)
os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'skill_certificates'), exist_ok=True)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf'}

# Database Models
class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    branch = db.Column(db.String(50), nullable=False)
    year = db.Column(db.String(10), nullable=False)
    profile_photo = db.Column(db.String(200), default='default.jpg')

class Internship(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    company = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(100), nullable=False)
    duration = db.Column(db.String(50), nullable=False)
    mode = db.Column(db.String(20), nullable=False)
    mentor = db.Column(db.String(100), nullable=False)
    report_file = db.Column(db.String(200), nullable=False)
    offer_letter_file = db.Column(db.String(200), nullable=False)
    status = db.Column(db.String(20), default='pending')
    student = db.relationship('Student', backref='internships')

class Skill(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    skill_name = db.Column(db.String(100), nullable=False)
    verified = db.Column(db.Boolean, default=False)
    student = db.relationship('Student', backref='skills')

class SkillCertificate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    certificate_name = db.Column(db.String(100), nullable=False)
    file_path = db.Column(db.String(200), nullable=False)
    verification_status = db.Column(db.String(20), default='pending')
    student = db.relationship('Student', backref='skill_certificates')

class Feedback(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    faculty_feedback = db.Column(db.Text, nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    student = db.relationship('Student', backref='feedbacks')

# Predefined accounts
FACULTY_EMAIL = 'faculty@internspectra.com'
FACULTY_PASS = generate_password_hash('faculty123')
PLACEMENT_EMAIL = 'placement@internspectra.com'
PLACEMENT_PASS = generate_password_hash('placement123')

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_file(file, upload_type):
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        if upload_type == 'profile':
            path = os.path.join(app.config['UPLOAD_FOLDER'], 'profile_photos', filename)
        elif upload_type == 'internship':
            path = os.path.join(app.config['UPLOAD_FOLDER'], 'internship_documents', filename)
        elif upload_type == 'certificate':
            path = os.path.join(app.config['UPLOAD_FOLDER'], 'skill_certificates', filename)
        file.save(path)
        return filename
    return None

# 🆕 ENHANCED AI SKILL ROADMAPS
SKILL_ROADMAPS = {
    'Python': {
        'next': ['Flask', 'Django', 'FastAPI'],
        'advanced': ['Machine Learning', 'Data Science', 'DevOps'],
        'icon': '🐍',
        'roadmap': 'Python 🐍 → Flask ⚡ → Django 🌐 → ML 🤖'
    },
    'JavaScript': {
        'next': ['React', 'Node.js', 'TypeScript'],
        'advanced': ['Next.js', 'GraphQL', 'Full Stack'],
        'icon': '⚡',
        'roadmap': 'JavaScript ⚡ → React ⚛️ → Node.js 🚀 → Full Stack 💻'
    },
    'HTML': {
        'next': ['CSS', 'JavaScript', 'React'],
        'advanced': ['Tailwind CSS', 'Bootstrap', 'UI/UX'],
        'icon': '📄',
        'roadmap': 'HTML 📄 → CSS 🎨 → JavaScript ⚡ → React ⚛️'
    },
    'CSS': {
        'next': ['JavaScript', 'Tailwind CSS', 'React'],
        'advanced': ['Sass', 'Animation', 'UI Design'],
        'icon': '🎨',
        'roadmap': 'CSS 🎨 → Tailwind 🎯 → JavaScript ⚡ → React ⚛️'
    },
    'React': {
        'next': ['Next.js', 'State Management', 'TypeScript'],
        'advanced': ['Full Stack', 'GraphQL', 'Performance'],
        'icon': '⚛️',
        'roadmap': 'React ⚛️ → Next.js 🚀 → TypeScript 🔧 → Full Stack 💻'
    },
    'Machine Learning': {
        'next': ['Deep Learning', 'NLP', 'Computer Vision'],
        'advanced': ['MLOps', 'Generative AI', 'Research'],
        'icon': '🤖',
        'roadmap': 'ML 🤖 → Deep Learning 🧠 → NLP 🗣️ → GenAI ✨'
    },
    'Data Analysis': {
        'next': ['SQL', 'Pandas', 'Power BI'],
        'advanced': ['Data Engineering', 'ML', 'Business Analytics'],
        'icon': '📊',
        'roadmap': 'Data Analysis 📊 → SQL 🗃️ → Pandas 🐼 → ML 🤖'
    }
}

def get_skill_recommendations(student):
    student_skills = Skill.query.filter_by(student_id=student.id).all()
    recommendations = []
    
    print(f"🔍 DEBUG: Processing skills: {[s.skill_name for s in student_skills]}")
    
    for skill in student_skills:
        skill_name = skill.skill_name.lower().strip()
        print(f"🔍 DEBUG: Checking skill '{skill_name}'")
        
        # Case-insensitive matching
        matched = False
        for roadmap_key in SKILL_ROADMAPS.keys():
            if roadmap_key.lower() in skill_name or skill_name in roadmap_key.lower():
                recs = SKILL_ROADMAPS[roadmap_key]['next']
                print(f"🔍 DEBUG: Found {len(recs)} recs for {skill_name}: {recs}")
                recommendations.extend(recs)
                matched = True
                break
        
        if not matched:
            print(f"🔍 DEBUG: No roadmap match for '{skill_name}'")
    
    unique_recs = list(set(recommendations))
    print(f"🔍 DEBUG: Final recommendations: {unique_recs[:5]}")
    return unique_recs[:5]

def get_skill_roadmaps(student):
    """Get detailed roadmap for each student skill"""
    student_skills = Skill.query.filter_by(student_id=student.id).all()
    roadmaps = {}
    for skill in student_skills:
        if skill.skill_name in SKILL_ROADMAPS:
            roadmap_data = SKILL_ROADMAPS[skill.skill_name]
            roadmaps[skill.skill_name] = {
                'next_skills': roadmap_data['next'],
                'roadmap_text': roadmap_data['roadmap'],
                'icon': roadmap_data['icon'],
                'verified': skill.verified
            }
    return roadmaps

INTERNSHIP_RECOMMENDATIONS = {
    'Python': 'Backend Developer Intern',
    'HTML': 'Frontend Developer Intern',
    'Machine Learning': 'AI Research Intern',
    'Data Analysis': 'Data Analyst Intern'
}

def get_internship_recommendations(student):
    student_skills = Skill.query.filter_by(student_id=student.id).all()
    recommendations = []
    for skill in student_skills:
        if skill.skill_name in INTERNSHIP_RECOMMENDATIONS:
            recommendations.append(INTERNSHIP_RECOMMENDATIONS[skill.skill_name])
    return list(set(recommendations))[:3]

def is_placement_ready(student_id):
    verified_skill = db.session.query(Skill).filter_by(student_id=student_id, verified=True).first()
    approved_internship = db.session.query(Internship).filter_by(student_id=student_id, status='approved').first()
    return verified_skill is not None and approved_internship is not None

# Routes
@app.route('/')
def home():
    return render_template('home.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])
        branch = request.form['branch']
        year = request.form['year']
        if Student.query.filter_by(email=email).first():
            flash('Email already registered!', 'error')
            return render_template('register.html')
        student = Student(name=name, email=email, password=password, branch=branch, year=year)
        db.session.add(student)
        db.session.commit()
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        if email == FACULTY_EMAIL and check_password_hash(FACULTY_PASS, password):
            session['user_type'] = 'faculty'
            session['email'] = email
            return redirect(url_for('faculty_dashboard'))
        if email == PLACEMENT_EMAIL and check_password_hash(PLACEMENT_PASS, password):
            session['user_type'] = 'placement'
            session['email'] = email
            return redirect(url_for('placement_dashboard'))
        student = Student.query.filter_by(email=email).first()
        if student and check_password_hash(student.password, password):
            session['user_type'] = 'student'
            session['student_id'] = student.id
            session['email'] = email
            return redirect(url_for('student_dashboard'))
        flash('Invalid credentials!', 'error')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully!', 'success')
    return redirect(url_for('home'))

@app.route('/student/dashboard')
def student_dashboard():
    if session.get('user_type') != 'student':
        return redirect(url_for('login'))
    student = Student.query.get(session['student_id'])
    verified_skills = Skill.query.filter_by(student_id=student.id, verified=True).all()
    all_skills = Skill.query.filter_by(student_id=student.id).all()
    recommendations = get_skill_recommendations(student)
    internship_recs = get_internship_recommendations(student)
    skill_roadmaps = get_skill_roadmaps(student)
    is_ready = is_placement_ready(student.id)
    notifications = []
    pending_internships = Internship.query.filter_by(student_id=student.id, status='pending').all()
    if pending_internships:
        notifications.append(f'{len(pending_internships)} internship(s) pending verification')
    pending_certs = SkillCertificate.query.filter_by(student_id=student.id, verification_status='pending').all()
    if pending_certs:
        notifications.append(f'{len(pending_certs)} skill certificate(s) pending')
    recent_feedback = Feedback.query.filter_by(student_id=student.id).order_by(Feedback.date.desc()).limit(3).all()
    if recent_feedback:
        notifications.append('New faculty feedback received')
    return render_template('student_dashboard.html', 
                         student=student, 
                         verified_skills=verified_skills,
                         all_skills=all_skills,
                         recommendations=recommendations,
                         internship_recs=internship_recs,
                         is_ready=is_ready,
                         notifications=notifications,
                         skill_roadmaps=skill_roadmaps)

@app.route('/student/internships')
def student_internships():
    if session.get('user_type') != 'student':
        return redirect(url_for('login'))
    student_id = session['student_id']
    internships = Internship.query.filter_by(student_id=student_id).order_by(Internship.id.desc()).all()
    return render_template('student_internships.html', internships=internships)

@app.route('/student/certificates')
def student_certificates():
    if session.get('user_type') != 'student':
        return redirect(url_for('login'))
    student_id = session['student_id']
    certificates = SkillCertificate.query.filter_by(student_id=student_id).order_by(SkillCertificate.id.desc()).all()
    return render_template('student_certificates.html', certificates=certificates)

# ... [Rest of your existing routes remain the same - add_internship, upload_skill_certificate, faculty routes, etc
@app.route('/student/add_internship', methods=['GET', 'POST'])
def add_internship():
    if session.get('user_type') != 'student':
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        company = request.form['company']
        role = request.form['role']
        duration = request.form['duration']
        mode = request.form['mode']
        mentor = request.form['mentor']
        
        report_file = request.files.get('report_file')
        offer_letter = request.files.get('offer_letter')
        
        report_filename = save_file(report_file, 'internship')
        offer_filename = save_file(offer_letter, 'internship')
        
        if report_filename and offer_filename:
            internship = Internship(
                student_id=session['student_id'],
                company=company,
                role=role,
                duration=duration,
                mode=mode,
                mentor=mentor,
                report_file=report_filename,
                offer_letter_file=offer_filename
            )
            db.session.add(internship)
            db.session.commit()
            flash('Internship submitted successfully! Awaiting faculty approval.', 'success')
            return redirect(url_for('student_dashboard'))
        else:
            flash('Please upload both report and offer letter!', 'error')
    
    return render_template('add_internship.html')

@app.route('/student/add_skill', methods=['POST'])
def add_skill():
    if session.get('user_type') != 'student':
        return redirect(url_for('login'))
    
    skill_name = request.form['skill_name'].strip()
    if skill_name:
        existing = Skill.query.filter_by(student_id=session['student_id'], skill_name=skill_name).first()
        if not existing:
            skill = Skill(student_id=session['student_id'], skill_name=skill_name)
            db.session.add(skill)
            db.session.commit()
            flash(f'Skill "{skill_name}" added successfully!', 'success')
        else:
            flash('Skill already exists!', 'error')
    return redirect(url_for('student_dashboard'))

@app.route('/student/upload_skill_certificate', methods=['GET', 'POST'])
def upload_skill_certificate():
    if session.get('user_type') != 'student':
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        certificate_name = request.form['certificate_name']
        file = request.files.get('certificate_file')
        
        filename = save_file(file, 'certificate')
        if filename:
            cert = SkillCertificate(
                student_id=session['student_id'],
                certificate_name=certificate_name,
                file_path=filename
            )
            db.session.add(cert)
            db.session.commit()
            flash('Skill certificate uploaded successfully! Awaiting faculty verification.', 'success')
            return redirect(url_for('student_dashboard'))
        else:
            flash('Please upload a valid certificate file!', 'error')
    
    return render_template('upload_skill_certificate.html')

@app.route('/student/upload_profile_photo', methods=['POST'])
def upload_profile_photo():
    if session.get('user_type') != 'student':
        return redirect(url_for('login'))
    
    file = request.files.get('profile_photo')
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'profile_photos', filename)
        file.save(filepath)
        
        student = Student.query.get(session['student_id'])
        student.profile_photo = filename
        db.session.commit()
        flash('Profile photo updated successfully!', 'success')
    else:
        flash('Please upload a valid image file!', 'error')
    
    return redirect(url_for('student_dashboard'))

# 🆕 UPDATED FACULTY DASHBOARD WITH ALL DATA
@app.route('/faculty/dashboard')
def faculty_dashboard():
    if session.get('user_type') != 'faculty':
        return redirect(url_for('login'))
    
    students = Student.query.all()
    pending_internships = Internship.query.filter_by(status='pending').all()
    all_internships = Internship.query.order_by(Internship.id.desc()).all()
    pending_certificates = SkillCertificate.query.filter_by(verification_status='pending').all()
    all_certificates = SkillCertificate.query.order_by(SkillCertificate.id.desc()).all()
    
    return render_template('faculty_dashboard.html',
                         students=students,
                         pending_internships=pending_internships,
                         all_internships=all_internships,
                         pending_certificates=pending_certificates,
                         all_certificates=all_certificates)

@app.route('/faculty/approve_internship/<int:intern_id>')
def approve_internship(intern_id):
    if session.get('user_type') != 'faculty':
        return redirect(url_for('login'))
    
    internship = Internship.query.get_or_404(intern_id)
    internship.status = 'approved'
    db.session.commit()
    flash('Internship approved successfully!', 'success')
    return redirect(url_for('faculty_dashboard'))

@app.route('/faculty/reject_internship/<int:intern_id>')
def reject_internship(intern_id):
    if session.get('user_type') != 'faculty':
        return redirect(url_for('login'))
    
    internship = Internship.query.get_or_404(intern_id)
    internship.status = 'rejected'
    db.session.commit()
    flash('Internship rejected!', 'warning')
    return redirect(url_for('faculty_dashboard'))

@app.route('/faculty/verify_certificate/<int:cert_id>')
def verify_certificate(cert_id):
    if session.get('user_type') != 'faculty':
        return redirect(url_for('login'))
    
    cert = SkillCertificate.query.get_or_404(cert_id)
    cert.verification_status = 'verified'
    
    # Also verify the associated skill
    skill_name = cert.certificate_name.split()[0]  # Extract main skill name
    skill = Skill.query.filter_by(student_id=cert.student_id, skill_name=skill_name).first()
    if skill:
        skill.verified = True
    
    db.session.commit()
    flash('Skill certificate verified!', 'success')
    return redirect(url_for('faculty_dashboard'))

@app.route('/faculty/reject_certificate/<int:cert_id>')
def reject_certificate(cert_id):
    if session.get('user_type') != 'faculty':
        return redirect(url_for('login'))
    
    cert = SkillCertificate.query.get_or_404(cert_id)
    cert.verification_status = 'rejected'
    db.session.commit()
    flash('Skill certificate rejected!', 'warning')
    return redirect(url_for('faculty_dashboard'))

@app.route('/faculty/add_feedback/<int:student_id>', methods=['POST'])
def add_feedback(student_id):
    if session.get('user_type') != 'faculty':
        return redirect(url_for('login'))
    
    feedback_text = request.form['feedback']
    feedback = Feedback(student_id=student_id, faculty_feedback=feedback_text)
    db.session.add(feedback)
    db.session.commit()
    flash('Feedback added successfully!', 'success')
    return redirect(url_for('faculty_dashboard'))
# ================= FILE DOWNLOAD ROUTES =================

@app.route('/download/internship/<filename>')
def download_internship_file(filename):
    return send_from_directory(
        os.path.join(app.config['UPLOAD_FOLDER'], 'internship_documents'),
        filename, as_attachment=True
    )

@app.route('/download/certificate/<filename>')
def download_certificate_file(filename):
    return send_from_directory(
        os.path.join(app.config['UPLOAD_FOLDER'], 'skill_certificates'),
        filename, as_attachment=True
    )

@app.route('/placement/dashboard')
def placement_dashboard():
    if session.get('user_type') != 'placement':
        return redirect(url_for('login'))
    
    # Stats for template
    stats = {
        'total_students': Student.query.count(),
        'placement_ready': 0,
        'approved_internships': Internship.query.filter_by(status='approved').count()
    }
    
    # Automatically shortlist placement-ready students
    placement_ready_students = []
    for student in Student.query.all():
        if is_placement_ready(student.id):
            stats['placement_ready'] += 1  # Update count
            verified_skills_count = db.session.query(Skill).filter_by(student_id=student.id, verified=True).count()
            approved_internship = Internship.query.filter_by(student_id=student.id, status='approved').first()
            internship_company = approved_internship.company if approved_internship else 'N/A'
            
            placement_ready_students.append({
                'student': student,
                'verified_skills_count': verified_skills_count,
                'internship_company': internship_company
            })
    
    return render_template(
        'placement_dashboard.html',
        placement_ready_students=placement_ready_students,
        stats=stats  # ← ADD THIS LINE
    )


@app.route('/uploads/<upload_type>/<filename>')
def uploaded_file(upload_type, filename):
    return send_from_directory(
        os.path.join(app.config['UPLOAD_FOLDER'], upload_type),
        filename
    )

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
