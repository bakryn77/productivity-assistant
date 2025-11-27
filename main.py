# ==========================
# IMPORTS & OPENAI CLIENT
# ==========================

import json
from openai import OpenAI
import time
import random

# ⚠️ Replace this with your real key locally, but NEVER share it or commit it.
client = OpenAI(api_key="YOUR_API_KEY_HERE")

# ==========================
# GLOBAL DATA (TASKS LIST)
# ==========================

# In v1, each task is just a string.
# Later we can upgrade tasks to dicts with category, estimate, done, etc.
tasks: list[dict] = []


# ==========================
# MEMORY FUNCTIONS (JSON)
# ==========================
def generate_task_id():
    return f"{random.randint(100, 999)}"

def save_tasks() -> None:
    """
    Save the current tasks list into tasks.json so the app remembers
    between runs.
    """
    with open("tasks.json", "w", encoding="utf-8") as f:
        json.dump(tasks, f, indent=2)


def load_tasks() -> None:
    global tasks
    try:
        with open("tasks.json", "r", encoding="utf-8") as f:
            tasks = json.load(f)

        # FIX: convert any string IDs to integers
        for t in tasks:
            if isinstance(t["id"], str) and t["id"].isdigit():
                t["id"] = int(t["id"])

    except FileNotFoundError:
        tasks = []


# ==========================
# MENU / UI
# ==========================

def show_menu() -> None:
    """Print the main menu options."""
    print("\n=== To-Do / Productivity Assistant ===")
    print("1) Add Task")
    print("2) Remove Task")
    print("3) View All Tasks")
    print("4) Edit Task")
    print("5) Mark Task as Done")
    print("6) Generate AI Plan")
    print("7) Generate Time-Blocked Schedule")
    print("8) Break Down a Task")
    print("9) Quit")


# ==========================
# CORE TASK OPERATIONS
# ==========================

def add_tasks() -> None:
    """Ask the user for a task and add it to the list."""

    # 1. Ask for task title
    title = input("Enter a task title: ").strip()
    if not title:
        print("Task cannot be empty.")
        return

    # 2. Ask for extra details (V2 upgrade)
    description = input("Description: ").strip()

    priority = input("Priority (low / medium / high): ").strip().lower()
    if priority not in ("low", "medium", "high"):
        priority = "medium"  # default value

    # 3. Build the task dictionary
    task = {
        "id": generate_task_id(),
        "title": title,
        "description": description,
        "priority": priority,
        "status": "pending",
        "created_at": time.strftime("%Y-%m-%d %H:%M"),
        "due_date": None,
        "updated_at": None
    }

    # 4. Add to list
    tasks.append(task)

    # 5. Save
    save_tasks()

    print(f"Task added: {title}")


def view_tasks() -> None:
    """Print all tasks with numbers. Just viewing, no saving."""
    if not tasks:
        print("No tasks added yet.")
        return

    print("\nYour tasks:")
    for task in tasks:
        print_task(task)

def find_task(task_id: int) -> dict | None:
    """Find a task by its ID."""
    for task in tasks:
        if task["id"] == task_id:
            return task
    return None

def edit_task(task_id: int) -> None:
    """Edit the fields of a task."""
    task = find_task(task_id)
    if not task:
        print("Task not found.")
        return
    print("\n---Edit Task---")
    print("Leave blank to keep current value. \n")

    # Ask for new fields
    new_title = input(f"New title ({task['title']}): ").strip()
    new_desc = input(f"New description ({task['description']}): ").strip()
    new_priority = input(f"New priority ({task['priority']}): ").strip().lower()
    new_due = input(f"New due date ({task['due_date']}): ").strip()

    # Update ONLY if user typed something
    if new_title:
        task["title"] = new_title

    if new_desc:
        task["description"] = new_desc

    if new_priority in ("low", "medium", "high"):
        task["priority"] = new_priority

    if new_due:
        task["due_date"] = new_due

    # Update the timestamp
    task["updated_at"] = time.strftime("%Y-%m-%d %H:%M")

    save_tasks()
    print("Task updated successfully!\n")

def mark_task_done(task_id: int) -> None:
    """Mark a task as completed."""
    task = find_task(task_id)
    if not task:
        print("Task not found.")
        return

    task["status"] = "done"
    task["updated_at"] = time.strftime("%Y-%m-%d %H:%M")

    save_tasks()
    print(f"Task '{task['title']}' marked as completed!\n")

def remove_tasks() -> None:
    global tasks  # must be first

    if not tasks:
        print("No tasks to remove.")
        return

    view_tasks()

    task_id_str = input("Enter the ID of the task to remove: ").strip()
    if not task_id_str.isdigit():
        print("Invalid ID. Must be a number.")
        return

    task_id = int(task_id_str)
    task = find_task(task_id)

    if not task:
        print("Task not found.")
        return

    # Remove the task
    tasks = [t for t in tasks if t["id"] != task_id]

    save_tasks()
    print(f"Removed task: {task['title']}")




# ==========================
# AI HELPERS
# ==========================

def _ensure_tasks_for_ai() -> bool:
    """
    Small helper to avoid repeating the same 'no tasks' check in each AI function.
    Returns True if there are tasks, False otherwise.
    """
    if not tasks:
        print("No tasks to plan. Add some tasks first.")
        return False
    return True


def _build_task_list_text() -> str:
    """Return tasks formatted as bullet points for the prompt."""
    return "\n".join(f"- {t['title']}" for t in tasks)


# ==========================
# AI FEATURE: GENERAL PLAN
# ==========================

def generate_ai_plan() -> None:
    """
    Ask the AI to create a general learning / work plan based on your current tasks
    and your focus on Python + Arduino electronics.
    """
    if not _ensure_tasks_for_ai():
        return

    task_list_text = _build_task_list_text()

    prompt = f"""
You are a productivity assistant with deep knowledge of efficient and effective
learning and skill-building. The user is self-teaching Python programming and 
Arduino/electronics, and aiming for about 6 hours of studying/building daily
(3–6 hours of deep work in 2 x 3-hour sessions).

Here is my current to-do list:
{task_list_text}

Please:
- Separate tasks into Coding (Python) / Electronics (Arduino) / Other.
- Create a clear plan for the day using these tasks.
- Focus on 2–3 deepwork blocks around Python + Electronics.
- Show which tasks should be done in which block.

Format the answer clearly with sections like:
- Overview
- Coding (Python)
- Electronics (Arduino)
- Other
- Suggested schedule (e.g. 10:00–13:00, 13:45–16:45, etc.)
"""

    print("\nAsking AI to generate a plan...\n")

    response = client.responses.create(
        model="gpt-4o",
        input=prompt,
    )

    ai_text = response.output[0].content[0].text

    print("=== AI-Generated Plan ===")
    print(ai_text)
    print("=========================")


# ==========================
# AI FEATURE: TIME-BLOCKED SCHEDULE
# ==========================

def generate_time_blocked_schedule() -> None:
    """
    Ask the AI to build a time-blocked schedule for a specific focused time window,
    balancing Python + Electronics.
    """
    if not _ensure_tasks_for_ai():
        return

    time_str = input("How many minutes do you have for focused work?: ").strip()

    if not time_str.isdigit():
        print("Invalid input. Please enter a number (e.g. 120).")
        return

    total_minutes = int(time_str)
    task_list_text = _build_task_list_text()

    prompt = f"""
You are my personal productivity coach.

I'm self-teaching two main tracks:
1) Python / AI / automation
2) Electronics / Arduino / robotics

Here is my current to-do list:
{task_list_text}

I have {total_minutes} minutes of focused work time.

Please:
- Create a realistic time-blocked schedule for this block.
- Make significant progress on BOTH Python and Electronics.
- Optionally include 1 "Other" block if it makes sense.
- Use 50–90 minute deepwork blocks.
- Aim for 2–4 hours total deep work on Python + Electronics (within the time available).
- Put blocks in a logical order to avoid burnout.
- Add short breaks if needed for focus.

Format the answer like:

Schedule:
HH:MM–HH:MM  [Category] – Task

Summary:
- Key focus areas
- Why this order works
"""

    print("\nAsking AI to create a time-blocked schedule...\n")

    response = client.responses.create(
        model="gpt-4o",
        input=prompt,
    )

    ai_text = response.output[0].content[0].text

    print("=== AI Time-Blocked Schedule ===")
    print(ai_text)
    print("================================")


# ==========================
# AI FEATURE: BREAK DOWN A TASK
# ==========================

def break_down_tasks() -> None:
    """Let the user pick a task by ID and ask the AI to break it down."""
    if not tasks:
        print("No tasks to break down.")
        return

    print("\nWhich task do you want to break down?")
    for task in tasks:
        print(f"[{task['id']}] {task['title']}")

    task_id_str = input("Enter the ID of the task: ").strip()
    if not task_id_str.isdigit():
        print("Invalid ID.")
        return

    task_id = int(task_id_str)
    task = find_task(task_id)

    if not task:
        print("Task not found.")
        return

    task_title = task["title"]

    prompt = f"""
You are an expert tutor and project planner.

Break down the following task into clear, actionable steps.
The user is learning Python and Arduino electronics.

Task:
"{task_title}"

Provide:
- Step-by-step instructions
- Tips for beginners
- What to watch out for
- How to maximize learning and retention
- How to measure progress
- Any small examples or practice ideas if needed
"""

    print("\nAsking AI to break down the task...\n")

    response = client.responses.create(
        model="gpt-4o",
        input=prompt,
    )

    ai_text = response.output[0].content[0].text

    print("=== Task Breakdown ===")
    print(ai_text)
    print("======================")


# ==========================
# MAIN PROGRAM LOOP
# ==========================

def print_task(task: dict) -> None:
    """Print one task in a clean, readable format."""
    print(f"[{task['id']}] {task['title']}")
    print(f"   Priority: {task['priority']}")
    print(f"   Status: {task['status']}")
    print(f"   Description: {task['description']}")
    print(f"   Due Date: {task['due_date']}")
    print(f"   Created: {task['created_at']}")
    print(f"   Updated: {task['updated_at']}")
    print()  # blank line for spacing

def main() -> None:
    """Main loop: load tasks, show menu, handle choices."""
    load_tasks()

    while True:
        show_menu()
        choice = input("Enter your choice: ").strip()

        if choice == '1':
            print("\n[Add Task]")
            add_tasks()

        elif choice == '2':
            print("\n[Remove Task]")
            remove_tasks()

        elif choice == '3':
            print("\n[View All Tasks]")
            view_tasks()

        elif choice == '4':
            task_id = int(input("Enter the ID of the task to edit: "))
            edit_task(task_id)

        elif choice == '5':
            task_id = int(input("Enter the ID of the task to mark done: "))
            mark_task_done(task_id)

        elif choice == '6':
            print("\n[Generate AI Plan]")
            generate_ai_plan()

        elif choice == '7':
            print("\n[Generate Time-Blocked Schedule]")
            generate_time_blocked_schedule()

        elif choice == '8':
            print("\n[Break Down a Task]")
            break_down_tasks()

        elif choice == '9':
            print("Quitting the program. Goodbye!")
            break

        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    main()
