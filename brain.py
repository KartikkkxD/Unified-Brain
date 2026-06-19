#!/usr/bin/env python3
import sys
import os
import argparse
import subprocess
from core.api import Brain

def get_brain(workspace: str) -> Brain:
    return Brain(workspace)

def check_git_repo(workspace: str) -> bool:
    return os.path.exists(os.path.join(workspace, ".git"))

def run_cmd(args) -> str:
    try:
        res = subprocess.run(args, capture_output=True, text=True, check=True)
        return res.stdout.strip()
    except subprocess.CalledProcessError as e:
        return f"Error: {e.stderr.strip()}"

def cmd_init(args):
    workspace = os.getcwd()
    # Write gitignore first
    gitignore_path = os.path.join(workspace, ".gitignore")
    ignore_content = ".unified_brain/memory.db\n__pycache__/\n*.pyc\n"
    
    if os.path.exists(gitignore_path):
        with open(gitignore_path, "r", encoding="utf-8") as f:
            content = f.read()
        if ".unified_brain/memory.db" not in content:
            with open(gitignore_path, "a", encoding="utf-8") as f:
                f.write("\n# Unified Brain local cache\n.unified_brain/memory.db\n__pycache__/\n*.pyc\n")
    else:
        with open(gitignore_path, "w", encoding="utf-8") as f:
            f.write(ignore_content)
            
    brain = get_brain(workspace)
    project = brain.init_project(name=args.name, description=args.desc, goal=args.goal)
    print(f"Initialized Unified Brain project '{project.name}' successfully!")
    print(f"Project ID: {project.project_id}")
    print("Local query cache database `.unified_brain/memory.db` configured and gitignored.")

def cmd_start(args):
    workspace = os.getcwd()
    brain = get_brain(workspace)
    
    # Check if project initialized
    if not brain.get_project():
        print("Error: Project not initialized. Run 'python brain.py init' first.")
        sys.exit(1)
        
    session = brain.start_session(agent_name=args.agent, goal=args.goal)
    print(f"Session #{session.id} started for agent '{session.agent_name}'.")
    print(f"Goal: {session.goal}")

def cmd_end(args):
    workspace = os.getcwd()
    brain = get_brain(workspace)
    
    # Check if active session exists
    active = brain.storage.get_active_session(brain.get_active_project())
    if not active:
        print("Error: No active session is running.")
        sys.exit(1)
        
    session = brain.end_session(status=args.status, summary=args.summary)
    print(f"Session #{session.id} ended with status '{session.status}'.")
    print("\n--- Session Summary ---")
    print(session.summary)
    
    # Show git suggestion
    print("\n--- Git Commit Suggestion ---")
    # Clean summary for commit msg
    clean_summary = session.summary.replace("\n", " ").replace('"', '\\"')
    if len(clean_summary) > 70:
        clean_summary = clean_summary[:67] + "..."
    commit_suggestion = f'python brain.py commit -m "feat({session.agent_name}): {clean_summary}"'
    print(f"Suggested Command:\n  {commit_suggestion}")
    
    # Show pending status
    if check_git_repo(workspace):
        print("\nPending changes in repository:")
        status_out = run_cmd(["git", "status", "-s"])
        print(status_out if status_out else "No changes detected.")
    else:
        print("\nNote: Git repository not detected. Initialize git to track history.")

def cmd_commit(args):
    workspace = os.getcwd()
    # Check if git is initialized
    if not check_git_repo(workspace):
        print("Git repository not initialized in this workspace. Initializing git...")
        run_cmd(["git", "init"])
        
    # Run git add and commit
    print("Staging files...")
    run_cmd(["git", "add", "."])
    
    print(f"Committing with message: '{args.message}'")
    commit_res = run_cmd(["git", "commit", "-m", args.message])
    print(commit_res)
    
    # Get last commit hash and update end session hash if applicable
    brain = get_brain(workspace)
    sessions = brain.get_sessions()
    if sessions:
        # Find last ended session
        ended_sessions = [s for s in sessions if s.status != "running"]
        if ended_sessions:
            last_ended = sorted(ended_sessions, key=lambda s: s.id, reverse=True)[0]
            # Get latest git hash
            git_hash = run_cmd(["git", "rev-parse", "HEAD"])
            if git_hash and "Error" not in git_hash:
                last_ended.commit_hash = git_hash
                brain.storage.save_session(last_ended)
                # Recompile status to write the hash in status docs
                from core.compiler import compile_status
                compile_status(brain.storage)
                print(f"Linked Git commit {git_hash[:7]} with Session #{last_ended.id}.")

def cmd_task(args):
    workspace = os.getcwd()
    brain = get_brain(workspace)
    
    if args.task_action == "add":
        task = brain.create_task(title=args.title, description=args.desc, task_id=args.id, relevant_files=args.files)
        print(f"Task created: [{task.id}] {task.title}")
    elif args.task_action == "update":
        task = brain.update_task(task_id=args.id, status=args.status, assigned_agent=args.agent, relevant_files=args.files)
        print(f"Task [{task.id}] updated successfully.")
        print(f"Status: {task.status} | Assignee: {task.assigned_agent}")
    elif args.task_action == "list":
        tasks = brain.get_tasks()
        if not tasks:
            print("No tasks found.")
            return
        print(f"{'ID':<10} | {'Title':<30} | {'Status':<12} | {'Assignee':<15}")
        print("-" * 78)
        for t in tasks:
            assignee = t.assigned_agent if t.assigned_agent else "Unassigned"
            print(f"{t.id:<10} | {t.title[:30]:<30} | {t.status:<12} | {assignee:<15}")

def cmd_decision(args):
    workspace = os.getcwd()
    brain = get_brain(workspace)
    
    adr = brain.add_decision(
        title=args.title,
        context=args.context,
        decision=args.decision,
        consequences=args.consequences,
        decision_id=args.id
    )
    print(f"Decision recorded successfully: [{adr.id}] {adr.title}")

def cmd_status(args):
    workspace = os.getcwd()
    brain = get_brain(workspace)
    from core.compiler import compile_status
    compile_status(brain.storage)
    
    status_md_path = os.path.join(workspace, ".unified_brain", "status.md")
    if os.path.exists(status_md_path):
        with open(status_md_path, "r", encoding="utf-8") as f:
            print(f.read())
    else:
        print("Project status not compiled. Run 'python brain.py init' first.")

def cmd_events(args):
    workspace = os.getcwd()
    brain = get_brain(workspace)
    events = brain.get_events()
    if not events:
        print("No events logged.")
        return
    print(f"{'Timestamp':<20} | {'Actor':<12} | {'Action':<15} | {'Target':<10} | {'Target ID':<10}")
    print("-" * 78)
    for e in events:
        print(f"{e.timestamp:<20} | {e.agent_name:<12} | {e.action:<15} | {e.target_type:<10} | {e.target_id:<10}")

def cmd_project(args):
    workspace = os.getcwd()
    brain = get_brain(workspace)
    if args.proj_action == "active":
        active_proj = brain.get_active_project()
        if active_proj:
            print(active_proj)
        else:
            print("No active project set.")
    elif args.proj_action == "set-active":
        brain.set_active_project(args.project_id)
        print(f"Active project set to '{args.project_id}'.")
    elif args.proj_action == "list":
        projects = brain.get_projects()
        if not projects:
            print("No projects found.")
            return
        print(f"{'Project ID':<15} | {'Project Name':<30} | {'Status':<12} | {'Phase':<10}")
        print("-" * 78)
        for p in projects:
            print(f"{p.project_id:<15} | {p.name[:30]:<30} | {p.status:<12} | {p.current_phase:<10}")

def cmd_boot(args):
    workspace = os.getcwd()
    brain = get_brain(workspace)
    briefing = brain.generate_boot_context()
    print(briefing)

def cmd_task_context(args):
    workspace = os.getcwd()
    brain = get_brain(workspace)
    try:
        context = brain.generate_task_context(args.task_id)
        print(context)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

def cmd_handoff(args):
    workspace = os.getcwd()
    brain = get_brain(workspace)
    if args.handoff_action == "create":
        h = brain.add_handoff(
            project_id=brain.get_active_project(),
            session_id=args.session_id,
            what_was_done=args.done,
            files_changed=args.files,
            remains=args.remains,
            risks=args.risks,
            project_stage=args.stage,
            completion_percentage=args.pct,
            current_objective=args.objective,
            recommended_next_action=args.action,
            critical_files=args.critical,
            next_task_id=args.next_task,
            next_agent=args.next_agent
        )
        print(f"Handoff recorded successfully: [{h.handoff_id}] for Session #{h.session_id}")
    elif args.handoff_action == "list":
        handoffs = brain.get_handoffs()
        if not handoffs:
            print("No handoffs found.")
            return
        print(f"{'Handoff ID':<12} | {'Session':<7} | {'Stage':<10} | {'Progress':<8} | {'Created At':<20}")
        print("-" * 78)
        for h in handoffs:
            print(f"{h.handoff_id:<12} | {h.session_id:<7} | {h.project_stage:<10} | {h.completion_percentage:>7}% | {h.created_at:<20}")
    elif args.handoff_action == "show":
        h = brain.storage.get_handoff(args.handoff_id)
        if not h:
            print(f"Error: Handoff with ID '{args.handoff_id}' not found.")
            return
        print(f"Handoff: {h.handoff_id}")
        print(f"Session: #{h.session_id} | Created At: {h.created_at}")
        print(f"Project Stage: {h.project_stage} | Completion: {h.completion_percentage}%")
        print(f"Current Objective: {h.current_objective}")
        print(f"Recommended Next Action: {h.recommended_next_action}")
        print(f"Critical Files: {h.critical_files}")
        print("-" * 50)
        print(f"What Was Done:\n{h.what_was_done}\n")
        print(f"Files Changed:\n{h.files_changed}\n")
        print(f"Remaining Work:\n{h.remains}\n")
        print(f"Risks / Notes:\n{h.risks}\n")
        if h.next_task_id:
            print(f"Next Task: {h.next_task_id}")
        if h.next_agent:
            print(f"Next Agent: {h.next_agent}")

def main():
    parser = argparse.ArgumentParser(description="Unified Brain Shared Memory System CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # init
    p_init = subparsers.add_parser("init", help="Initialize project memory")
    p_init.add_argument("--name", required=True, help="Project name")
    p_init.add_argument("--desc", required=True, help="Project description")
    p_init.add_argument("--goal", required=True, help="Project core goal")
    p_init.set_defaults(func=cmd_init)

    # start
    p_start = subparsers.add_parser("start", help="Start agent session")
    p_start.add_argument("--agent", required=True, help="Agent name")
    p_start.add_argument("--goal", required=True, help="Goal of this session")
    p_start.set_defaults(func=cmd_start)

    # end
    p_end = subparsers.add_parser("end", help="End agent session")
    p_end.add_argument("--status", required=True, choices=["success", "failed", "incomplete"], help="Session outcome status")
    p_end.add_argument("--summary", required=True, help="Detailed summary of work done")
    p_end.set_defaults(func=cmd_end)

    # commit
    p_commit = subparsers.add_parser("commit", help="Commit pending session changes to git")
    p_commit.add_argument("-m", "--message", required=True, help="Commit message")
    p_commit.set_defaults(func=cmd_commit)

    # task
    p_task = subparsers.add_parser("task", help="Manage task board")
    p_task.set_defaults(func=cmd_task)
    task_sub = p_task.add_subparsers(dest="task_action", required=True)
    
    t_add = task_sub.add_parser("add", help="Add a new task")
    t_add.add_argument("--title", required=True, help="Task title")
    t_add.add_argument("--desc", required=True, help="Task description")
    t_add.add_argument("--id", help="Optional specific task ID")
    t_add.add_argument("--files", help="Relevant files for the task (comma-separated)")
    
    t_update = task_sub.add_parser("update", help="Update existing task status")
    t_update.add_argument("--id", required=True, help="Task ID")
    t_update.add_argument("--status", choices=["todo", "in_progress", "completed", "blocked"], help="New status")
    t_update.add_argument("--agent", help="Assigned agent")
    t_update.add_argument("--files", help="Relevant files for the task (comma-separated)")
    
    t_list = task_sub.add_parser("list", help="List all tasks")

    # decision
    p_dec = subparsers.add_parser("decision", help="Record an architectural decision (ADR)")
    p_dec.add_argument("--title", required=True, help="Title of decision")
    p_dec.add_argument("--context", required=True, help="Background context")
    p_dec.add_argument("--decision", required=True, help="Details of decision made")
    p_dec.add_argument("--consequences", help="Pros, cons, and side effects")
    p_dec.add_argument("--id", help="Optional specific decision ID")
    p_dec.set_defaults(func=cmd_decision)

    # status
    p_status = subparsers.add_parser("status", help="Show compiled status summary")
    p_status.set_defaults(func=cmd_status)

    # events
    p_events = subparsers.add_parser("events", help="Show all event logs")
    p_events.set_defaults(func=cmd_events)

    # project
    p_project = subparsers.add_parser("project", help="Manage active project configuration")
    p_project.set_defaults(func=cmd_project)
    proj_sub = p_project.add_subparsers(dest="proj_action", required=True)
    
    p_active = proj_sub.add_parser("active", help="Get currently active project ID")
    
    p_set_active = proj_sub.add_parser("set-active", help="Set currently active project ID")
    p_set_active.add_argument("project_id", help="Project ID/name to set active")
    
    proj_sub.add_parser("list", help="List all projects")

    # boot
    p_boot = subparsers.add_parser("boot", help="Generate agent startup briefing")
    p_boot.set_defaults(func=cmd_boot)

    # task-context
    p_task_context = subparsers.add_parser("task-context", help="Show context briefing for a specific task")
    p_task_context.add_argument("task_id", help="ID of the task to get context for")
    p_task_context.set_defaults(func=cmd_task_context)

    # handoff
    p_handoff = subparsers.add_parser("handoff", help="Manage handoff snapshots")
    p_handoff.set_defaults(func=cmd_handoff)
    handoff_sub = p_handoff.add_subparsers(dest="handoff_action", required=True)
    
    h_create = handoff_sub.add_parser("create", help="Create a handoff manually")
    h_create.add_argument("--session-id", type=int, required=True, help="Session ID")
    h_create.add_argument("--done", required=True, help="What was done in the session")
    h_create.add_argument("--files", required=True, help="Comma-separated files changed")
    h_create.add_argument("--remains", required=True, help="Remaining work")
    h_create.add_argument("--risks", required=True, help="Risks or notes")
    h_create.add_argument("--stage", required=True, help="Project stage")
    h_create.add_argument("--pct", type=int, required=True, help="Completion percentage")
    h_create.add_argument("--objective", required=True, help="Current objective")
    h_create.add_argument("--action", required=True, help="Recommended next action")
    h_create.add_argument("--critical", required=True, help="Comma-separated critical files to check next")
    h_create.add_argument("--next-task", help="Recommended next task ID")
    h_create.add_argument("--next-agent", help="Recommended next agent")

    h_list = handoff_sub.add_parser("list", help="List all handoffs for the active project")
    
    h_show = handoff_sub.add_parser("show", help="Show details of a specific handoff")
    h_show.add_argument("handoff_id", help="Handoff ID")

    args = parser.parse_args()
    
    # Execute subcommand func
    args.func(args)

if __name__ == "__main__":
    main()
