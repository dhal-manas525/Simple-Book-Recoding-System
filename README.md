# Book Recording System 📚
### Academic Database Management System (DBMS) Project for MCA Course

A complete, production-ready, full-stack **Book Recording System** built with **Python, Flask, and MongoDB Atlas (Cloud Database)**. Designed specifically for academic evaluation, demonstrations, and viva examinations.

---

## 📑 Table of Contents

1. [Project Overview](#project-overview)
2. [Key Features](#key-features)
3. [Technology Stack](#technology-stack)
4. [Database Architecture & Collections](#database-architecture--collections)
5. [Step-by-Step MongoDB Atlas Setup Guide](#step-by-step-mongodb-atlas-setup-guide)
   - [Step 1: Create a Free MongoDB Atlas Account](#step-1-create-a-free-mongodb-atlas-account)
   - [Step 2: Deploy a Free M0 Cluster](#step-2-deploy-a-free-m0-cluster)
   - [Step 3: Create a Database User](#step-3-create-a-database-user)
   - [Step 4: Configure Network Access (IP Whitelist)](#step-4-configure-network-access-ip-whitelist)
   - [Step 5: Obtain Your Connection String](#step-5-obtain-your-connection-string)
6. [Local Environment Configuration (.env)](#local-environment-configuration-env)
7. [Installation & Startup Guide in VS Code](#installation--startup-guide-in-vs-code)
8. [Sample Data Seeding](#sample-data-seeding)
9. [Project Directory Structure](#project-directory-structure)
10. [Troubleshooting Common Issues](#troubleshooting-common-issues)
11. [MCA Viva / Academic Key Concepts](#mca-viva--academic-key-concepts)

---

## 1. Project Overview

The **Book Recording System** is a computerized library and book inventory management platform designed to replace manual ledger recording in academic institutions. The system maintains high concurrency control, prevents race conditions during book checkout, enforces relational integrity between students and book loans via MongoDB ObjectId references, and connects automatically to **MongoDB Atlas Cloud Database** without needing MongoDB Community Server or MongoDB Compass installed locally.

---

## 2. Key Features

- **Automatic MongoDB Atlas Connection**: Automatically pings and verifies cloud cluster connectivity upon Flask startup.
- **Real-Time Dynamic Dashboard**: Displays live counts for book titles, total copies, copies available, currently borrowed copies, registered students, and overdue books directly aggregated from MongoDB.
- **Book Management (CRUD)**:
  - Add new textbook titles with author, category, ISBN, publisher, publication year, and inventory count.
  - Search books instantly by title, author, category, ISBN, or publisher.
  - Edit textbook details with intelligent inventory protection (cannot reduce total copies below currently issued copies).
  - Protected deletion: Books with active loans cannot be deleted until returned.
- **Student Management (CRUD)**:
  - Register students with unique roll numbers, full name, mobile number, and email.
  - Real-time search across roll numbers and student names.
  - Comprehensive individual student borrowing history profile.
  - Protected deletion: Students with active unreturned books cannot be deleted.
- **Circulation Desk (Book Issue & Return)**:
  - Safe checkout: Prevents duplicate issue of the same title to the same student and blocks checkout when available stock is 0.
  - Atomic inventory decrement (`$inc: { available_copies: -1 }`) prevents race conditions.
  - Return desk: Single-click book return restoring stock inventory (`$inc: { available_copies: +1 }`).
  - Automatic overdue detection based on 14-day loan duration.
- **Database Status & Diagnostics**:
  - Live latency monitor (ping in milliseconds).
  - Masked connection string display (protects credentials).
  - Document counter per collection.

---

## 3. Technology Stack

- **Backend**: Python 3.10+ with Flask 3.x
- **Database**: MongoDB Atlas (Cloud Database Deployment)
- **Database Driver**: PyMongo 4.x with DNS SRV support (`dnspython`)
- **Environment Management**: `python-dotenv`
- **Frontend**: Semantic HTML5, Modern Pure CSS3 (Responsive Grid/Flexbox), JavaScript (Fetch API & DOM)
- **Development Tool**: Visual Studio Code (VS Code)

> **Note**: No React, Node.js, or TypeScript are used. The application uses clean, beginner-friendly standard web technologies and Jinja2 templates.

---

## 4. Database Architecture & Collections

The application uses the `book_record_system` database on MongoDB Atlas with three interconnected collections:

### 1. `books` Collection
| Field | Type | Description |
| :--- | :--- | :--- |
| `_id` | ObjectId | Unique document identifier (Primary Key) |
| `title` | String | Book title (Required, Indexed) |
| `author` | String | Author name(s) (Required, Indexed) |
| `category` | String | Subject / Department (Indexed) |
| `isbn` | String | International Standard Book Number (Unique, Sparse Index) |
| `publisher` | String | Publishing company |
| `publication_year`| Integer | Year of publication |
| `total_copies` | Integer | Total inventory count (≥ 1) |
| `available_copies`| Integer | Current available checkout stock (0 to total_copies) |
| `created_at` | DateTime (UTC) | Record creation timestamp |

### 2. `students` Collection
| Field | Type | Description |
| :--- | :--- | :--- |
| `_id` | ObjectId | Unique document identifier (Primary Key) |
| `student_name` | String | Student's full name (Required, Indexed) |
| `roll_no` | String | College Roll Number (Required, Unique Index) |
| `mobile` | String | Mobile contact number |
| `email` | String | Student email address |
| `created_at` | DateTime (UTC) | Registration timestamp |

### 3. `issue_records` Collection
| Field | Type | Description |
| :--- | :--- | :--- |
| `_id` | ObjectId | Unique transaction identifier |
| `book_id` | ObjectId | Reference to `books._id` |
| `student_id` | ObjectId | Reference to `students._id` |
| `issue_date` | DateTime (UTC) | Date of book checkout |
| `due_date` | DateTime (UTC) | Return due date (Default: Issue + 14 days) |
| `return_date` | DateTime (UTC) | Actual return date (null while active) |
| `status` | String | `"Issued"` or `"Returned"` (Indexed) |

---

## 5. Step-by-Step MongoDB Atlas Setup Guide

> [!IMPORTANT]
> You **do not** need to install MongoDB Community Server or MongoDB Compass on your computer. MongoDB Atlas runs completely in the cloud for free.

### Step 1: Create a Free MongoDB Atlas Account
1. Open your browser and go to: [https://www.mongodb.com/cloud/atlas/register](https://www.mongodb.com/cloud/atlas/register)
2. Sign up with your email or Google account.
3. Complete the brief questionnaire (e.g. Learning / Student).

### Step 2: Deploy a Free M0 Cluster
1. On the Atlas dashboard, click **"Create Deployment"** (or **"Build a Database"**).
2. Choose the **M0 Free** (Shared) tier:
   - Provider: **AWS**, **Google Cloud**, or **Azure**.
   - Region: Choose the region nearest to you (e.g. `ap-south-1` Mumbai, `us-east-1`, etc.).
   - Name: You can keep `Cluster0` or name it as you prefer.
3. Click **"Create"**.

### Step 3: Create a Database User
1. When prompted for authentication credentials (or go to **Security &rarr; Database Access**):
2. Select **Username and Password** authentication.
3. Enter a username (e.g., `dbadmin`).
4. Enter or generate a password (e.g., `LibraryPass123!`).
5. Set Database User Privileges to **Read and write to any database** (Atlas admin or `readWriteAnyDatabase`).
6. Click **"Create User"** or **"Add User"**.
> ⚠️ **Important**: Note down your password. Never share your password in public repositories or commits.

### Step 4: Configure Network Access (IP Whitelist)
1. In the left navigation menu, under **Security**, click **Network Access**.
2. Click **"Add IP Address"**.
3. Click the button **"Allow Access from Anywhere"** (this enters `0.0.0.0/0`).
4. Click **"Confirm"**.
*(Allowing 0.0.0.0/0 ensures your local VS Code terminal can connect to Atlas regardless of Wi-Fi changes or dynamic IP allocation).*

### Step 5: Obtain Your Connection String
1. In the left navigation menu, click **Database** (under Deployment).
2. On your cluster card, click the **"Connect"** button.
3. Under "Choose a connection method", select **"Drivers"**.
4. Driver: Select **Python**, Version: **3.12 or later**.
5. Copy the connection string provided. It will look like:
   ```text
   mongodb+srv://<username>:<password>@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority
   ```

---

## 6. Local Environment Configuration (.env)

In the root of the project folder, locate or create the `.env` file (copied from `.env.example`):

```bash
# 1. Replace <username> and <password> with your actual database credentials created in Step 3
MONGODB_URI=mongodb+srv://dbadmin:LibraryPass123!@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority

# 2. Database Name
MONGODB_DATABASE=book_record_system

# 3. Secret key for Flask session signing
SECRET_KEY=dev_secret_key_change_in_production_12345
```

> [!CAUTION]
> If your password contains special characters like `@`, `:`, `/`, or `%`, URL-encode them (e.g. `@` becomes `%40`) or use an alphanumeric password.

---

## 7. Installation & Startup Guide in VS Code

### 1. Open the Project in VS Code
Open VS Code, select **File &rarr; Open Folder...**, and select the `Simple_book_recording_system` directory.

### 2. Open Integrated Terminal
Press `` Ctrl + ` `` (or select **Terminal &rarr; New Terminal**).

### 3. Install Python Dependencies
Run:
```powershell
python -m pip install -r requirements.txt
```

### 4. Configure Your `.env`
Ensure your MongoDB Atlas connection string is saved in `.env`.

### 5. Start the Application
Run:
```powershell
python app.py
```

You will see output similar to:
```text
=================================================================
   BOOK RECORDING SYSTEM - MCA DBMS PROJECT
=================================================================
[1] Loading environment configuration...
[2] Initializing MongoDB Atlas connection...
[*] Connecting to MongoDB Atlas (mongodb+srv://dbadmin:****@cluster0...)...

=================================================================
 [SUCCESS] CONNECTED TO MONGODB ATLAS 
=================================================================
 [+] Database:    book_record_system
 [+] Ping Latency: 42.15 ms
 [+] Collections: books, students, issue_records
 [+] Indexes:     Verified and configured successfully
=================================================================

[3] System Readiness Status:
    >> Database: CONNECTED to MongoDB Atlas
    >> Ping:     42.15 ms

[4] Starting Flask development server...
    >> Access application at: http://127.0.0.1:5000
=================================================================
```

### 6. Open in Browser
Visit **[http://127.0.0.1:5000](http://127.0.0.1:5000)** in Google Chrome, Microsoft Edge, or Firefox.

---

## 8. Sample Data Seeding

To quickly populate realistic MCA textbooks and sample students without entering data manually:

### Option A: From the Terminal
Run:
```powershell
python seed.py
```

### Option B: From the Web UI
Navigate to **Settings / Database Status** (`http://127.0.0.1:5000/settings`) and click **"Load Sample Data"**.

> **Note**: The seed script is completely idempotent. Running it multiple times will skip records that already exist and will never create duplicates or fake issue records.

---

## 9. Project Directory Structure

```text
Simple_book_recording_system/
│
├── app.py                      # Main Flask application and server runner
├── config.py                   # Environment variable loader and security helpers
├── database.py                 # PyMongo connection manager, ping tester & index creator
├── seed.py                     # Optional sample textbook & student seeder
├── requirements.txt            # Python dependencies list
├── .env.example                # Configuration template
├── .env                        # Local credentials (excluded by .gitignore)
├── .gitignore                  # Git exclusion rules
│
├── models/                     # Business logic and database operations
│   ├── __init__.py             # Serialization utilities (ObjectId/datetime to JSON)
│   ├── book.py                 # Book CRUD, stock validation & deletion constraints
│   ├── student.py              # Student CRUD & borrowing history aggregations
│   ├── issue.py                # Atomic issue & return operations, stock sync
│   └── dashboard.py            # Real-time statistics aggregation pipelines
│
├── routes/                     # Modular Flask Blueprints
│   ├── __init__.py
│   ├── dashboard_routes.py     # Dashboard view and JSON stats endpoint
│   ├── book_routes.py          # Book list, search, add, edit, delete routes
│   ├── student_routes.py       # Student list, search, add, edit, history routes
│   ├── issue_routes.py         # Issue book, return book & history routes
│   └── settings_routes.py      # Database diagnostics, test connection, seed routes
│
├── templates/                  # Jinja2 HTML templates
│   ├── base.html               # Responsive layout, sidebar, header, flash alerts
│   ├── dashboard.html          # Metric cards and recent activity table
│   ├── books.html              # Book catalog table, modals, stock badges
│   ├── students.html           # Student directory table, registration modals
│   ├── student_history.html    # Individual student borrowing audit trail
│   ├── issue_book.html         # Book checkout form with live stock feedback
│   ├── return_book.html        # Return processing desk with return modal
│   ├── issue_history.html      # Circulation log with status filters
│   ├── settings.html           # Cloud database status & interactive setup guide
│   ├── 404.html                # Page not found error view
│   └── 500.html                # Internal server error view
│
├── static/                     # Static assets
│   ├── css/
│   │   └── style.css           # Modern pure CSS stylesheet (responsive, no frameworks)
│   └── js/
│       ├── app.js              # Sidebar toggle, modal dialogs, alert dismissal
│       ├── books.js            # Book modal pre-fill and deletion confirmation
│       ├── students.js         # Student modal pre-fill and deletion checks
│       └── issues.js           # Live stock availability checker and return handling
│
└── tests/                      # Automated test verification suite
    ├── test_suite.py           # Blueprint and route rendering unit tests
    └── test_integration.py     # End-to-end database operations & stock verification
```

---

## 10. Troubleshooting Common Issues

### 1. `ServerSelectionTimeoutError` / Connection Timed Out
- **Cause**: Your IP address is not whitelisted in MongoDB Atlas.
- **Solution**: Go to MongoDB Atlas &rarr; **Security** &rarr; **Network Access** &rarr; Ensure `0.0.0.0/0` (Allow Access from Anywhere) is active.

### 2. `OperationFailure: Authentication failed`
- **Cause**: Incorrect username or password in `MONGODB_URI`.
- **Solution**: 
  - Check your database user in **Security &rarr; Database Access**.
  - If your password contains `@` or `#`, change it to a clean alphanumeric password (e.g. `BookSystem2024Pass`).
  - Update `.env` and restart the application.

### 3. `ConfigurationError: The "dnspython" module must be installed`
- **Cause**: PyMongo requires `dnspython` to parse `mongodb+srv://` URLs.
- **Solution**: Run `python -m pip install dnspython`.

### 4. SSL / Certificate Verification Error on Windows
- **Solution**: The application automatically binds `certifi.where()` as the root CA bundle in `database.py`. Ensure `certifi` is installed (`python -m pip install certifi`).

---

## 11. MCA Viva / Academic Key Concepts

When presenting this project for your MCA DBMS lab or coursework viva, highlight these architectural points:

1. **Document-Oriented Database vs Relational**:
   - Stores flexible JSON-like BSON documents.
   - Referenced relationships (`book_id` and `student_id` stored as `ObjectId` inside `issue_records`) paired with `$lookup` aggregation pipelines simulate foreign key joins.
2. **Atomic Inventory Decrements (`$inc`)**:
   - `books.update_one({"_id": book_id, "available_copies": {"$gt": 0}}, {"$inc": {"available_copies": -1}})`
   - Explains how race conditions and double-spending are solved atomically at the database engine level.
3. **Database Indexing**:
   - Unique index on `roll_no` guarantees no two students share the same ID.
   - Sparse unique index on `isbn` guarantees unique ISBNs while allowing legacy books without ISBNs.
   - Compound and single-field indexes on `status`, `due_date`, and `title` ensure $O(\log N)$ query speed.
4. **Security & Separation of Concerns**:
   - Cloud credentials never exposed in frontend HTML or JavaScript.
   - Environment-based configuration adhering to Twelve-Factor App principles.
