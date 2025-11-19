from flask import Flask, request, redirect, session, url_for, flash, render_template_string
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# ---------------- APP CONFIG ----------------
app = Flask(__name__)
app.secret_key = "supersecretkey"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///ems.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

# ---------------- DATABASE MODELS ----------------
class Employee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(100))
    role = db.Column(db.String(20), default="employee")
    salary = db.Column(db.Float, default=0.0)
    join_date = db.Column(db.Date, default=datetime.utcnow)


class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150))
    description = db.Column(db.Text)
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)


class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150))
    description = db.Column(db.Text)
    employee_id = db.Column(db.Integer, db.ForeignKey("employee.id"))
    project_id = db.Column(db.Integer, db.ForeignKey("project.id"))
    status = db.Column(db.String(50), default="Pending")
    employee = db.relationship("Employee", backref="tasks", lazy=True)
    project = db.relationship("Project", backref="tasks", lazy=True)


# ---------------- BASE TEMPLATE ----------------
base_html = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>{{ title if title else 'EMS' }}</title>
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
  <style>
    body { background: #f7f9fb; }
    .navbar-brand { font-weight: bold; }
    .card { border-radius: 15px; }
  </style>
</head>
<body>
<nav class="navbar navbar-expand-lg navbar-dark bg-primary">
  <div class="container-fluid">
    <a class="navbar-brand" href="/">EMS</a>
    {% if session.get('user') %}
      <div><a href="{{ url_for('logout') }}" class="btn btn-light btn-sm">Logout</a></div>
    {% endif %}
  </div>
</nav>
<div class="container mt-4">
  {% with messages = get_flashed_messages() %}
    {% if messages %}
      <div class="alert alert-info">{{ messages[0] }}</div>
    {% endif %}
  {% endwith %}
  {{ body|safe }}
</div>
</body>
</html>
"""

# ---------------- RENDER FUNCTION ----------------
def render_page(body, **context):
    return render_template_string(base_html, body=body, **context)


# ---------------- ROUTES ----------------
@app.route("/", methods=["GET", "POST"])
def login():
    body = """
    <div class='row justify-content-center'>
      <div class='col-md-4'>
        <div class='card shadow p-4'>
          <h3 class='text-center mb-3'>Login</h3>
          <form method='POST'>
            <div class='mb-3'>
              <label>Email</label>
              <input type='email' name='email' class='form-control' required>
            </div>
            <div class='mb-3'>
              <label>Password</label>
              <input type='password' name='password' class='form-control' required>
            </div>
            <div class='mb-3'>
              <label>Role</label>
              <select name='role' class='form-select'>
                <option value='admin'>Admin</option>
                <option value='employee'>Employee</option>
              </select>
            </div>
            <button type='submit' class='btn btn-primary w-100'>Login</button>
          </form>
        </div>
      </div>
    </div>
    """

    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        role = request.form["role"]

        if role == "admin":
            if email == "admin@ems.com" and password == "admin123":
                session["user"] = "admin"
                return redirect(url_for("admin_dashboard"))
            flash("Invalid admin credentials")
        else:
            emp = Employee.query.filter_by(email=email, password=password).first()
            if emp:
                session["user"] = emp.id
                return redirect(url_for("employee_dashboard"))
            flash("Invalid employee credentials")

    return render_page(body, title="Login")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully!")
    return redirect("/")


# ---------------- ADMIN DASHBOARD ----------------
@app.route("/admin")
def admin_dashboard():
    if session.get("user") != "admin":
        return redirect("/")
    body = """
    <h2>Welcome, Admin</h2>
    <div class='row mt-3'>
      <div class='col-md-3'><a href='/admin/employees' class='btn btn-primary w-100'>Manage Employees</a></div>
      <div class='col-md-3'><a href='/admin/projects' class='btn btn-secondary w-100'>Manage Projects</a></div>
      <div class='col-md-3'><a href='/admin/tasks' class='btn btn-info w-100'>Manage Tasks</a></div>
    </div>
    """
    return render_page(body, title="Admin Dashboard")


# ---------------- EMPLOYEE DASHBOARD ----------------
@app.route("/employee")
def employee_dashboard():
    if not session.get("user") or session.get("user") == "admin":
        return redirect("/")
    emp = Employee.query.get(session["user"])
    tasks = Task.query.filter_by(employee_id=emp.id).all()
    task_list = "".join(
        [f"<li class='list-group-item d-flex justify-content-between'><b>{t.title}</b> <span class='badge bg-{'success' if t.status=='Completed' else 'warning'}'>{t.status}</span></li>"
         for t in tasks]
    ) or "<li class='list-group-item'>No tasks assigned.</li>"
    body = f"""
    <h3>Welcome, {emp.name}</h3>
    <p><b>Email:</b> {emp.email}</p>
    <p><b>Salary:</b> ₹{emp.salary}</p>
    <hr>
    <h5>Your Tasks</h5>
    <ul class='list-group'>{task_list}</ul>
    """
    return render_page(body, title="Employee Dashboard")


# ---------------- EMPLOYEE MANAGEMENT ----------------
@app.route("/admin/employees")
def manage_employees():
    if session.get("user") != "admin":
        return redirect("/")
    employees = Employee.query.all()
    rows = "".join(
        [f"<tr><td>{e.id}</td><td>{e.name}</td><td>{e.email}</td><td>{e.salary}</td>"
         f"<td><a href='/admin/employee/edit/{e.id}' class='btn btn-warning btn-sm'>Edit</a> "
         f"<a href='/admin/employee/delete/{e.id}' class='btn btn-danger btn-sm'>Delete</a></td></tr>"
         for e in employees]
    )
    body = f"""
    <h3>Manage Employees</h3>
    <a href='/admin/employee/add' class='btn btn-success mb-3'>Add Employee</a>
    <table class='table table-bordered'><thead><tr><th>ID</th><th>Name</th><th>Email</th><th>Salary</th><th>Action</th></tr></thead>
    <tbody>{rows}</tbody></table>
    """
    return render_page(body, title="Manage Employees")


@app.route("/admin/employee/add", methods=["GET", "POST"])
def add_employee():
    if request.method == "POST":
        emp = Employee(
            name=request.form["name"],
            email=request.form["email"],
            password=request.form["password"],
            salary=float(request.form["salary"]),
        )
        db.session.add(emp)
        db.session.commit()
        flash("Employee added successfully!")
        return redirect("/admin/employees")

    body = """
    <h3>Add Employee</h3>
    <form method='POST'>
      <div class='mb-3'><label>Name</label><input name='name' class='form-control' required></div>
      <div class='mb-3'><label>Email</label><input name='email' type='email' class='form-control' required></div>
      <div class='mb-3'><label>Password</label><input name='password' type='password' class='form-control' required></div>
      <div class='mb-3'><label>Salary</label><input name='salary' type='number' step='0.01' class='form-control' required></div>
      <button class='btn btn-primary'>Save</button>
    </form>
    """
    return render_page(body, title="Add Employee")


@app.route("/admin/employee/edit/<int:id>", methods=["GET", "POST"])
def edit_employee(id):
    emp = Employee.query.get_or_404(id)
    if request.method == "POST":
        emp.name = request.form["name"]
        emp.email = request.form["email"]
        emp.password = request.form["password"]
        emp.salary = float(request.form["salary"])
        db.session.commit()
        flash("Employee updated successfully!")
        return redirect("/admin/employees")

    body = f"""
    <h3>Edit Employee</h3>
    <form method='POST'>
      <div class='mb-3'><label>Name</label><input name='name' class='form-control' value='{emp.name}'></div>
      <div class='mb-3'><label>Email</label><input name='email' class='form-control' value='{emp.email}'></div>
      <div class='mb-3'><label>Password</label><input name='password' class='form-control' value='{emp.password}'></div>
      <div class='mb-3'><label>Salary</label><input name='salary' type='number' class='form-control' value='{emp.salary}'></div>
      <button class='btn btn-primary'>Update</button>
    </form>
    """
    return render_page(body, title="Edit Employee")


@app.route("/admin/employee/delete/<int:id>")
def delete_employee(id):
    Employee.query.filter_by(id=id).delete()
    db.session.commit()
    flash("Employee deleted successfully!")
    return redirect("/admin/employees")


# ---------------- PROJECTS ----------------
@app.route("/admin/projects", methods=["GET", "POST"])
def manage_projects():
    if request.method == "POST":
        p = Project(
            name=request.form["name"],
            description=request.form["description"],
            start_date=datetime.strptime(request.form["start"], "%Y-%m-%d"),
            end_date=datetime.strptime(request.form["end"], "%Y-%m-%d"),
        )
        db.session.add(p)
        db.session.commit()
        flash("Project added!")
        return redirect("/admin/projects")

    projects = Project.query.all()
    rows = "".join(
        [f"<tr><td>{p.id}</td><td>{p.name}</td><td>{p.description}</td><td><a href='/admin/project/delete/{p.id}' class='btn btn-danger btn-sm'>Delete</a></td></tr>"
         for p in projects]
    )
    body = f"""
    <h3>Manage Projects</h3>
    <form method='POST' class='p-3 border mb-3'>
      <input name='name' placeholder='Project Name' class='form-control mb-2'>
      <textarea name='description' placeholder='Description' class='form-control mb-2'></textarea>
      <div class='row'><div class='col'><input type='date' name='start' class='form-control'></div>
      <div class='col'><input type='date' name='end' class='form-control'></div></div>
      <button class='btn btn-success mt-2'>Add Project</button>
    </form>
    <table class='table table-bordered'><thead><tr><th>ID</th><th>Name</th><th>Description</th><th>Action</th></tr></thead>
    <tbody>{rows}</tbody></table>
    """
    return render_page(body, title="Manage Projects")


@app.route("/admin/project/delete/<int:id>")
def delete_project(id):
    Project.query.filter_by(id=id).delete()
    db.session.commit()
    flash("Project deleted!")
    return redirect("/admin/projects")


# ---------------- TASKS ----------------
@app.route("/admin/tasks", methods=["GET", "POST"])
def manage_tasks():
    employees = Employee.query.all()
    projects = Project.query.all()

    if request.method == "POST":
        t = Task(
            title=request.form["title"],
            description=request.form["description"],
            employee_id=int(request.form["employee"]),
            project_id=int(request.form["project"]),
        )
        db.session.add(t)
        db.session.commit()
        flash("Task added!")
        return redirect("/admin/tasks")

    tasks = Task.query.all()
    rows = "".join(
        [f"<tr><td>{t.id}</td><td>{t.title}</td><td>{t.employee.name if t.employee else ''}</td><td>{t.status}</td><td><a href='/admin/task/delete/{t.id}' class='btn btn-danger btn-sm'>Delete</a></td></tr>"
         for t in tasks]
    )
    emp_opts = "".join([f"<option value='{e.id}'>{e.name}</option>" for e in employees])
    proj_opts = "".join([f"<option value='{p.id}'>{p.name}</option>" for p in projects])
    body = f"""
    <h3>Manage Tasks</h3>
    <form method='POST' class='p-3 border mb-3'>
      <input name='title' placeholder='Task Title' class='form-control mb-2'>
      <textarea name='description' placeholder='Description' class='form-control mb-2'></textarea>
      <select name='employee' class='form-select mb-2'>{emp_opts}</select>
      <select name='project' class='form-select mb-2'>{proj_opts}</select>
      <button class='btn btn-success'>Add Task</button>
    </form>
    <table class='table table-bordered'><thead><tr><th>ID</th><th>Title</th><th>Employee</th><th>Status</th><th>Action</th></tr></thead>
    <tbody>{rows}</tbody></table>
    """
    return render_page(body, title="Manage Tasks")


@app.route("/admin/task/delete/<int:id>")
def delete_task(id):
    Task.query.filter_by(id=id).delete()
    db.session.commit()
    flash("Task deleted!")
    return redirect("/admin/tasks")


# ---------------- MAIN ----------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
