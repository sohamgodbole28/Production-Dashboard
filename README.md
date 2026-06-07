# Manufacturing Record Management System

A simple, practical, and production-usable Manufacturing Record Management System built with Python, FastAPI, PostgreSQL, Jinja2 templates, and Bootstrap.

## Tech Stack
* **Backend**: Python FastAPI
* **Database**: PostgreSQL (SQLAlchemy ORM)
* **Frontend**: Server-rendered HTML pages with Jinja2 templates & Bootstrap styling
* **Excel Parsing/Export**: `openpyxl`, `pandas`
* **Authentication**: Cookie session middleware (no JWT) with bcrypt password hashing

---

## Project Structure
```text
f:/Production Dashboard v2/
├── app.py              # Main FastAPI application & routes
├── database.py         # SQLAlchemy connection & session setup
├── models.py           # SQL Database schemas (User & Record tables)
├── import_excel.py     # Excel parsing, validation, and data cleaning
├── requirements.txt    # Python dependencies list
├── static/
│   └── style.css       # Slate industrial theme styles
└── templates/
    ├── layout.html         # Base template layout
    ├── login.html          # Admin login form
    ├── search.html         # Main dashboard search & results
    ├── record_details.html # Detailed view of individual records
    ├── admin.html          # Password-protected admin CRUD list
    ├── admin_add.html      # Record creation form (with duplicate warning)
    ├── admin_edit.html     # Record modification form (with duplicate warning)
    └── import_excel.html   # Excel upload & import stats report
```

---

## Setup & Installation

### 1. Prerequisite: PostgreSQL Database
Make sure PostgreSQL is installed and running on your local machine.
1. Log in to your PostgreSQL server.
2. Create a new database named `manufacturing_db`:
   ```sql
   CREATE DATABASE manufacturing_db;
   ```
3. By default, the app expects the database user to be `postgres` and password to be `postgres`. You can customize this by creating a `.env` file in the project root:
   ```env
   POSTGRES_USER=your_postgres_username
   POSTGRES_PASSWORD=your_postgres_password
   POSTGRES_DB=manufacturing_db
   POSTGRES_HOST=localhost
   POSTGRES_PORT=5432
   ```

### 2. Create Virtual Environment & Install Dependencies
Run the following commands in your terminal:
```bash
# Create a virtual environment
python -m venv venv

# Activate virtual environment (Windows)
venv\Scripts\activate

# Install requirements
pip install -r requirements.txt
```

### 3. Running the Application
Start the FastAPI server using Uvicorn:
```bash
uvicorn app:app --host 127.0.0.1 --port 8000 --reload
```
Open `http://127.0.0.1:8000` in your web browser.

---

## Key Features

### 1. Automatic Database Seeding on First Launch
Upon the first startup, the application automatically:
1. Detects that the database is empty and creates the tables (`users` and `records`).
2. Reads the initial Excel dataset (`F:\Production Dashboard\Sept 2025.xlsx`).
3. Normalizes and cleans the data, runs duplicate check validations, and inserts records into PostgreSQL.
4. Creates a default administrator account.

### 2. Default Administrator Credentials
* **Username**: `admin`
* **Password**: `admin123`

*Note: On first login, a prominent yellow security warning banner will be displayed advising you to change this default password immediately. You can update it in the Admin Settings panel on the right side of the Admin dashboard.*

### 3. Data Cleaning Rules (Automatic)
Before storing any record, the system applies these cleaning routines:
* **Fitting Type**: Trim, convert to uppercase, normalize multiple spaces (e.g. `r  tee` -> `R TEE`).
* **Part Code**: Trim and convert to uppercase (e.g. `bs9bl0254em4` -> `BS9BL0254EM4`).
* **PPS Number**: Trim, strip any trailing `.0` (from Excel float conversions), and remove any leading `pps` prefixes (e.g. `PPS-12345` -> `12345`).

### 4. Duplicate Detection
When adding or editing a record through the Admin panel, the system checks if a record with the same `fitting_type`, `pps_no`, and `part_code` already exists. If found:
* It interrupts the process and displays a **"Possible Duplicate Record Found!"** warning screen.
* You can choose to click **"Cancel"** to return or **"Save Anyway"** to force save the entry.

### 5. Excel Export
Click the **"Export Filtered to Excel"** button on the homepage to generate a download of the active search results. The export respects all active search filters (e.g., searching for `BEND` will export only BEND records).
