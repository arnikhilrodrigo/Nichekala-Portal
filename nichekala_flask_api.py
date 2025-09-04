def ensure_db():
    if not os.path.exists(DATA_PATH):
        seed = {
            "users": {
                "cofounder@nichekala.com": {"email": "cofounder@nichekala.com","password": "demo123","role": "COFOUNDER","name": "Nikhil Rodrigo"},
                "team@nichekala.com": {"email": "team@nichekala.com","password": "demo123","role": "TEAM","name": "Priya (Team)"},
                "client@nichekala.com": {"email": "client@nichekala.com","password": "demo123","role": "CLIENT","name": "Mr. Client"},
            },
            "projects": {}
        }
        with open(DATA_PATH,"w",encoding="utf-8") as f: json.dump(seed,f,indent=2)
# nichekala_flask_api.py
# Nichekala Portal – Flask API for Lovable / Postman
# Run: pip install -r requirements.txt && python nichekala_flask_api.py

import os, json, uuid
from datetime import datetime
from typing import Dict, Any
from flask import Flask, request, jsonify
from flask_cors import CORS

DATA_PATH = "nichekala_portal_data.json"
app = Flask(__name__)
CORS(app)

# Add a new invoice to a stage in a project
@app.post("/projects/<project_id>/stages/<stage_id>/invoices")
def add_invoice_to_stage(project_id, stage_id):
    user, err = require_auth()
    if err:
        return err
    db = load_db()
    project = db["projects"].get(project_id)
    if not project:
        return error("Project not found", 404)
    if stage_id not in project["stages"]:
        return error("Stage not found", 404)
    body = request.get_json(force=True, silent=True) or {}
    invoice_id = str(uuid.uuid4())
    invoice = {
        "id": invoice_id,
        "stage_id": stage_id,
        "amount": body.get("amount", 0),
        "description": body.get("description", ""),
        "created_at": now_str(),
        "created_by": user["email"]
    }
    project["invoices"].append(invoice)
    save_db(db)
    return jsonify(invoice), 201


def now_str(): return datetime.now().strftime("%Y-%m-%d %H:%M")

# Endpoint to create a new stage for a project
@app.post("/projects/<project_id>/stages")
def create_stage(project_id):
    user, err = require_auth()
    if err:
        return err
    db = load_db()
    project = db["projects"].get(project_id)
    if not project:
        return error("Project not found", 404)
    if user["role"] != "COFOUNDER":
        return error("Only cofounders can create stages", 403)
    body = request.get_json(force=True, silent=True) or {}
    name = body.get("name")
    lead_email = body.get("lead_email")
    if not name or not lead_email:
        return error("name and lead_email required", 400)
    stage_id = str(uuid.uuid4())
    stage = {"id": stage_id, "name": name, "lead_email": lead_email, "created_at": now_str()}
    project["stages"][stage_id] = stage
    save_db(db)
    return jsonify(stage), 201

# Endpoint to list all stages for a project
@app.get("/projects/<project_id>/stages")
def list_stages(project_id):
    user, err = require_auth()
    if err:
        return err
    db = load_db()
    project = db["projects"].get(project_id)
    if not project:
        return error("Project not found", 404)
    return jsonify(list(project["stages"].values()))

# Endpoint to update a project's stage details
@app.patch("/projects/<project_id>/stages/<stage_id>")
def update_stage(project_id, stage_id):
    user, err = require_auth()
    if err:
        return err
    db = load_db()
    project = db["projects"].get(project_id)
    if not project:
        return error("Project not found", 404)
    stage = project["stages"].get(stage_id)
    if not stage:
        return error("Stage not found", 404)
    body = request.get_json(force=True, silent=True) or {}
    # Update allowed fields
    if "name" in body:
        stage["name"] = body["name"]
    if "lead_email" in body:
        stage["lead_email"] = body["lead_email"]
    # Add more fields as needed
    save_db(db)
    return jsonify(stage)

def load_db()->Dict[str,Any]: ensure_db(); return json.load(open(DATA_PATH,"r",encoding="utf-8"))
def save_db(db:Dict[str,Any]): json.dump(db,open(DATA_PATH,"w",encoding="utf-8"),indent=2,ensure_ascii=False)

SESSIONS:Dict[str,str]={}
def error(msg,code): return jsonify({"detail":msg}),code
def require_auth():
    auth=request.headers.get("Authorization","")
    if not auth.lower().startswith("bearer "): return None,error("Missing or invalid Authorization header",401)
    token=auth.split(" ",1)[1].strip(); email=SESSIONS.get(token)
    if not email: return None,error("Invalid/expired token",401)
    db=load_db(); user=db["users"].get(email)
    if not user: return None,error("User not found",401)
    return user,None

@app.get("/health")
def health(): return jsonify({"ok":True,"time":now_str()})

@app.post("/auth/login")
def login():
    body=request.get_json(force=True,silent=True) or {}; email=body.get("email"); password=body.get("password")
    db=load_db(); user=db["users"].get(email)
    if not user or user.get("password")!=password: return error("Invalid email or password",401)
    token=str(uuid.uuid4()); SESSIONS[token]=user["email"]
    return jsonify({"token":token,"email":user["email"],"role":user["role"],"name":user["name"]})

@app.get("/projects")
def list_projects():
    user,err=require_auth(); 
    if err: return err
    db=load_db(); return jsonify(list(db["projects"].values()))


@app.post("/projects")
def create_project():
    user,err=require_auth()
    if err: return err
    if user["role"]!="COFOUNDER": return error("Only cofounders can create projects",403)
    body=request.get_json(force=True,silent=True) or {}
    name,code=body.get("name"),body.get("code")
    if not name or not code: return error("name and code required",400)
    db=load_db(); pid=str(uuid.uuid4())

    # Define default stages and detailed tasks for each stage
    default_stages = [
        ("Kickoff", [
            "Client meeting",
            "Site visit (with client)",
            "Site survey (by surveyor, client to arrange)",
            "Client questionnaire",
            "Client meeting",
            "Finalizing project brief",
            "Site analysis (contextual study)",
            "Vaastu zoning of plan",
            "Spatial zoning (zoning for spaces)",
            "Mood board preparation (reference images)",
            "Conceptual 3D massing model",
            "Client Presentation – 1 (Concept presentation)",
            "Sign-off (Concept Stage closure by client)"
        ]),
        ("Concept Stage", [
            "Design iterations / brainstorming of ideas",
            "Furniture layout",
            "Floor plans",
            "3D views",
            "Physical model study",
            "Vaastu compliance check (final)",
            "Daylight analysis (natural lighting study)",
            "Circulation diagram (space usage)",
            "Client Presentation – 2 (Prelim design presentation)",
            "Revisions (by Nichekala)",
            "Client Presentation – 3 (Prelim design presentation, updated)",
            "Sign-off (Preliminary Stage closure by client)"
        ]),
        ("Approval Stage", [
            "Send preliminary plan for building permission approval (Nichekala + Client + Approval authority)",
            "Soil test (at site, client responsibility)",
            "Initial structural drawings (Nichekala + Structural consultant)",
            "Initial MEP drawings (Nichekala + MEP consultant)",
            "Initial BOQ discussion (Nichekala + BOQ consultant)",
            "Preparation of drawing list (Nichekala)"
        ]),
        ("Construction Stage (Working Drawings & Site Start)", [
            "Architectural working drawings – Set 1",
            "Structural drawings (Structural consultant)",
            "Architectural working drawings – Set 2",
            "MEP drawings set (MEP consultant)",
            "Final Bill of Quantities",
            "Client Presentation – 4 (Drawings handover to contractor)",
            "Interior 3D views (presentation)",
            "Tile selection (with client)",
            "Material finishes selection",
            "Architectural working drawings – Set 3",
            "Client Presentation – 5",
            "Revisions (by Nichekala)",
            "Client Presentation – 6"
        ]),
        ("Interior Execution Stage", [
            "Cabinetry drawings",
            "False ceiling drawings",
            "Product/artefacts selection",
            "Furniture selection",
            "Lighting layout drawings",
            "Interior BOQ (final)",
            "Client Presentation – 7 (Interior drawings handover to contractor)",
            "Site inspections (timely, by Nichekala + contractor)"
        ]),
        ("Project Handover Stage", [
            "Project documentation (final set)",
            "Project booklet handover (to client)"
        ])
    ]
    stages = {}
    tasks = {}
    for stage_name, task_names in default_stages:
        stage_id = str(uuid.uuid4())
        stages[stage_id] = {
            "id": stage_id,
            "name": stage_name,
            "created_at": now_str(),
            "lead_email": user["email"]
        }
        for task_name in task_names:
            task_id = str(uuid.uuid4())
            tasks[task_id] = {
                "id": task_id,
                "stage_id": stage_id,
                "name": task_name,
                "status": "pending",
                "created_at": now_str()
            }

    prj={
        "id":pid,
        "name":name,
        "code":code,
        "created_by":user["email"],
        "created_at":now_str(),
        "stages":stages,
        "tasks":tasks,
        "invoices":[]
    }
    db["projects"][pid]=prj; save_db(db); return jsonify(prj)

# New endpoint to get a project by its ID
@app.get("/projects/<project_id>")
def get_project(project_id):
    user, err = require_auth()
    if err:
        return err
    db = load_db()
    project = db["projects"].get(project_id)
    if not project:
        return error("Project not found", 404)
    return jsonify(project)


# List all tasks for a stage
@app.get("/projects/<project_id>/stages/<stage_id>/tasks")
def list_tasks_for_stage(project_id, stage_id):
    user, err = require_auth()
    if err:
        return err
    db = load_db()
    project = db["projects"].get(project_id)
    if not project:
        return error("Project not found", 404)
    tasks = [task for task in project["tasks"].values() if task["stage_id"] == stage_id]
    return jsonify(tasks)

# Add a new task to a stage
@app.post("/projects/<project_id>/stages/<stage_id>/tasks")
def add_task_to_stage(project_id, stage_id):
    user, err = require_auth()
    if err:
        return err
    db = load_db()
    project = db["projects"].get(project_id)
    if not project:
        return error("Project not found", 404)
    if stage_id not in project["stages"]:
        return error("Stage not found", 404)
    body = request.get_json(force=True, silent=True) or {}
    name = body.get("name")
    if not name:
        return error("Task name required", 400)
    task_id = str(uuid.uuid4())
    task = {
        "id": task_id,
        "stage_id": stage_id,
        "name": name,
        "status": body.get("status", "pending"),
        "created_at": now_str()
    }
    project["tasks"][task_id] = task
    save_db(db)
    return jsonify(task), 201

# Update a task
@app.patch("/projects/<project_id>/tasks/<task_id>")
def update_task(project_id, task_id):
    user, err = require_auth()
    if err:
        return err
    db = load_db()
    project = db["projects"].get(project_id)
    if not project:
        return error("Project not found", 404)
    task = project["tasks"].get(task_id)
    if not task:
        return error("Task not found", 404)
    body = request.get_json(force=True, silent=True) or {}
    if "name" in body:
        task["name"] = body["name"]
    if "status" in body:
        task["status"] = body["status"]
    save_db(db)
    return jsonify(task)

@app.get("/projects/<project_id>/stages/<stage_id>/invoices")
def list_invoices_for_stage(project_id, stage_id):
    user, err = require_auth()
    if err:
        return err
    db = load_db()
    project = db["projects"].get(project_id)
    if not project:
        return error("Project not found", 404)
    if stage_id not in project["stages"]:
        return error("Stage not found", 404)
    invoices = [inv for inv in project["invoices"] if inv["stage_id"] == stage_id]
    return jsonify(invoices)

if __name__=="__main__":
    app.run(host="0.0.0.0",port=5000,debug=True)

# List all tasks for a stage
@app.get("/projects/<project_id>/stages/<stage_id>/tasks")
def list_tasks_for_stage(project_id, stage_id):
    user, err = require_auth()
    if err:
        return err
    db = load_db()
    project = db["projects"].get(project_id)
    if not project:
        return error("Project not found", 404)
    tasks = [task for task in project["tasks"].values() if task["stage_id"] == stage_id]
    return jsonify(tasks)

# Add a new task to a stage
@app.post("/projects/<project_id>/stages/<stage_id>/tasks")
def add_task_to_stage(project_id, stage_id):
    user, err = require_auth()
    if err:
        return err
    db = load_db()
    project = db["projects"].get(project_id)
    if not project:
        return error("Project not found", 404)
    if stage_id not in project["stages"]:
        return error("Stage not found", 404)
    body = request.get_json(force=True, silent=True) or {}
    name = body.get("name")
    if not name:
        return error("Task name required", 400)
    task_id = str(uuid.uuid4())
    task = {
        "id": task_id,
        "stage_id": stage_id,
        "name": name,
        "status": body.get("status", "pending"),
        "created_at": now_str()
    }
    project["tasks"][task_id] = task
    save_db(db)
    return jsonify(task), 201

# Update a task
@app.patch("/projects/<project_id>/tasks/<task_id>")
def update_task(project_id, task_id):
    user, err = require_auth()
    if err:
        return err
    db = load_db()
    project = db["projects"].get(project_id)
    if not project:
        return error("Project not found", 404)
    task = project["tasks"].get(task_id)
    if not task:
        return error("Task not found", 404)
    body = request.get_json(force=True, silent=True) or {}
    if "name" in body:
        task["name"] = body["name"]
    if "status" in body:
        task["status"] = body["status"]
    save_db(db)
    return jsonify(task)
