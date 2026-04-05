import os
import sqlite3
from datetime import datetime

BASE_DIR = "Job_applications"
DB_FILE = "jobApplications.db"
VALID_STATUSES = {"Applied", "Interview", "Rejected"}
IGNORE = {"omcdonald", "resume",  "coverletter"}

# ---------------
# Database setup
# ---------------
def init_db():
    conn = sqlite3.connect(DB_FILE)
    if (conn):
        print("Database connected successfully.")
        conn.execute('''
                        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT,
            role TEXT,
            date_applied TEXT,
            status TEXT
        )
                    ''')
        
        conn.commit()
        conn.close()
    else:
        print("Failed to connect to the database.")

# ---------------
# Role extraction from filename
# ---------------
def is_resume(filename):
    # Only process resumes, not cover letters.
    lower = filename.lower()
    return (lower.endswith((".pdf", ".docx")) 
        and "resume" in lower 
        and "cover" not in lower 
        and "letter" not in lower)

def extract_role(filename):
    name = os.path.splitext(filename)[0]
    parts = name.split("_")

    parts = [p for p in parts if p.lower() not in IGNORE and p.isalpha()]
    return " ".join(parts) if parts else "Unknown"

# ---------------
# Import from folders
# ---------------
def import_applications():
    conn = sqlite3.connect(DB_FILE)
    inserted = 0
    skipped = 0

    for root, dirs, files in os.walk(BASE_DIR):
        relative_path = os.path.relpath(root, BASE_DIR)

        company = relative_path.split(os.sep)[0]
        if company == ".":
            continue  

        resumes = [f for f in files if is_resume(f)]
        if not resumes:
            continue
        
        # Get last modified time
        resumes.sort(key=lambda f: os.path.getmtime(os.path.join(root, f)), reverse=True)
        best = resumes[0]

        file_path = os.path.join(root, best)
        role = extract_role(best)
        date_applied = datetime.fromtimestamp(os.path.getmtime(file_path)).strftime("%Y-%m-%d")

        # Insert into DB
        cursor = conn.execute(
            "INSERT OR IGNORE INTO applications (company, role, date_applied, status) VALUES (?, ?, ?, ?)",
            (company, role, date_applied, "Applied")
        )


        if cursor.rowcount:
            inserted += 1
        else:
            skipped += 1

    conn.commit()
    conn.close()

    print(f"✅ Import complete — {inserted} added, {skipped} duplicate(s) skipped.")


# -----------------------------
# VIEW ALL APPLICATIONS
# -----------------------------
def view_applications():
    conn = sqlite3.connect(DB_FILE)
    rows = conn.execute("SELECT * FROM applications ORDER BY date_applied DESC").fetchall()
    conn.close()

    if not rows:
        print("\nNo applications found.")
        return

    print("\n--- Applications ---")
    print(f"\n{'ID':<5} {'Company':<20} {'Role':<30} {'Date':<12} {'Status'}")
    print("-" * 75)
    for row in rows:
        print(f"{row[0]:<5} {row[1]:<20} {row[2]:<30} {row[3]:<12} {row[4]}")

# -----------------------------
# UPDATE STATUS
# -----------------------------
def update_status():
    view_applications()
    app_id = input("\nEnter application ID to update: ").strip()
    print(f"Statuses: {", ".join(sorted(VALID_STATUSES))}")
    new_status = input("Enter new status: ").strip().title()

    if new_status not in VALID_STATUSES:
        print(f"❌ Invalid status. Choose from: {', '.join(sorted(VALID_STATUSES))}")
        return

    conn = sqlite3.connect(DB_FILE)
    cursor = conn.execute("""
        UPDATE applications
        SET status = ?
        WHERE id = ?
        """, (new_status, app_id))

    conn.commit()
    conn.close()

    if cursor.rowcount:
        print(f"✅ Application #{app_id} updated to '{new_status}'.")
    else:
        print(f"❌ No application found with ID {app_id}.")

# -----------------------------
# RESET DB
# -----------------------------
def reset_db():
    confirm = input("Are you sure you want to delete all data? (yes/no): ").strip().lower()
    if confirm == "yes": 
        conn = sqlite3.connect(DB_FILE)
        conn.execute("DELETE FROM applications")
        conn.execute("DELETE FROM sqlite_sequence WHERE name='applications'")
        conn.commit()
        conn.close()
        print("✅ All applications deleted. IDs reset.")
    else:
        print("Reset cancelled.")

# -----------------------------
# SIMPLE CLI MENU
# -----------------------------
def menu():
    while True:
        print("\n--- Application Tracker ---")
        print("1. Import applications from folders")
        print("2. View all applications")
        print("3. Update application status")
        print("4. Reset application list")
        print("5. Exit")

        choice = input("Choose an option: ")

        if choice == "1":
            import_applications()
        elif choice == "2":
            view_applications()
        elif choice == "3":
            update_status()
        elif choice == "4":
            reset_db()
        elif choice == "5":
            print("Goodbye 👋")
            break
        else:
            print("Invalid option.")


# -----------------------------
# MAIN
# -----------------------------
if __name__ == "__main__":
    init_db()
    menu()