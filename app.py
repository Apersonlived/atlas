
import streamlit as st

from database import (
    initialize_database,
    create_project,
    get_projects,
    create_task,
    get_tasks,
    complete_task
)

# -------------------------
# Page configuration
# -------------------------

st.set_page_config(
    page_title="ANCHOR | Your Focus Companion",
    page_icon="⚓",
    layout="wide"
)

initialize_database()

st.title("⚓ ANCHOR")
st.caption("Less planning. More execution.")

# -------------------------
# Sidebar: Project creation
# -------------------------

st.sidebar.title("Your Workspace")

with st.sidebar.form("project_form"):
    st.subheader("Create a project")

    project_name = st.text_input("Project name")
    project_description = st.text_area("Description")

    submitted = st.form_submit_button("Create project")

    if submitted:
        if project_name.strip():
            create_project(
                project_name.strip(),
                project_description.strip()
            )
            st.success("Project created!")
            st.rerun()
        else:
            st.warning("Please enter a project name.")

# -------------------------
# Load projects
# -------------------------

projects = get_projects()

if not projects:
    st.info(
        "Welcome to ANCHOR! Create your first project "
        "using the sidebar."
    )
    st.stop()

project = st.selectbox(
    "Select your active project",
    projects,
    format_func=lambda p: p["name"]
)

st.subheader(project["name"])

if project["description"]:
    st.write(project["description"])

# -------------------------
# Task creation
# -------------------------

st.divider()
st.subheader("Add a task")

with st.form("task_form"):
    task_title = st.text_input("What needs to be done?")
    task_description = st.text_area("Additional details")

    priority = st.selectbox(
        "Priority",
        ["high", "medium", "low"]
    )

    submitted = st.form_submit_button("Add task")

    if submitted:
        if task_title.strip():
            create_task(
                project["id"],
                task_title.strip(),
                task_description.strip(),
                priority
            )
            st.success("Task added!")
            st.rerun()
        else:
            st.warning("Enter a task title.")

# -------------------------
# Task dashboard
# -------------------------

st.divider()
st.subheader("Your tasks")

tasks = get_tasks(project["id"])

pending = [t for t in tasks if t["status"] == "pending"]
completed = [t for t in tasks if t["status"] == "completed"]

col1, col2, col3 = st.columns(3)

col1.metric("Total tasks", len(tasks))
col2.metric("Pending", len(pending))
col3.metric("Completed", len(completed))

st.progress(
    len(completed) / len(tasks) if tasks else 0
)

st.caption("Project completion progress")

# -------------------------
# Display pending tasks
# -------------------------

st.markdown("### To do")

if not pending:
    st.success("No pending tasks. Well done!")

for task in pending:
    with st.container(border=True):
        col1, col2 = st.columns([4, 1])

        with col1:
            st.write(f"**{task['title']}**")
            st.caption(
                f"Priority: {task['priority'].upper()}"
            )

            if task["description"]:
                st.write(task["description"])

        with col2:
            if st.button(
                "Complete",
                key=f"complete_{task['id']}"
            ):
                complete_task(task["id"])
                st.rerun()

# -------------------------
# Completed tasks
# -------------------------

with st.expander("View completed tasks"):
    if completed:
        for task in completed:
            st.write(f"✅ ~~{task['title']}~~")
    else:
        st.caption("No completed tasks yet.")
