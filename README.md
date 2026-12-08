<div align="center">

# 🚑 Ambulance Dispatch System

### A simulated emergency control room: smart dispatch, live fleet map, and analytics in one desktop app

<p>
  <img src="https://img.shields.io/badge/Python-3.8+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/PyQt5-GUI-41CD52?style=for-the-badge&logo=qt&logoColor=white" alt="PyQt5">
  <img src="https://img.shields.io/badge/SQLite-Database-003B57?style=for-the-badge&logo=sqlite&logoColor=white" alt="SQLite">
  <img src="https://img.shields.io/badge/Matplotlib-Charts-11557C?style=for-the-badge&logo=plotly&logoColor=white" alt="Matplotlib">
</p>
<p>
  <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey?style=flat-square" alt="Platform">
  <img src="https://img.shields.io/badge/Status-Portfolio%20Demo-orange?style=flat-square" alt="Status">
  <img src="https://img.shields.io/badge/Architecture-MVC--style-blueviolet?style=flat-square" alt="Architecture">
  <img src="https://img.shields.io/badge/License-MIT-green?style=flat-square" alt="License">
</p>

</div>

---

## 📌 Overview

**Ambulance Dispatch System** simulates the workflow of a real emergency control room. Dispatchers log incidents, the engine ranks them by severity and picks the nearest eligible ambulance using the **Haversine formula**, and supervisors watch the fleet on an interactive map and review performance in embedded analytics.

It is built to showcase clean layered design (UI, services, persistence), role-based access, and data-driven reporting in a single, self-contained desktop app.

<table>
<tr>
<td align="center" width="25%"><h3>⚡</h3><b>Smart Dispatch</b><br><sub>Severity-ordered queue + nearest eligible unit</sub></td>
<td align="center" width="25%"><h3>🗺</h3><b>Live Fleet Map</b><br><sub>Interactive OpenStreetMap with simulated markers</sub></td>
<td align="center" width="25%"><h3>📈</h3><b>Analytics</b><br><sub>4 embedded Matplotlib charts + CSV export</sub></td>
<td align="center" width="25%"><h3>🔐</h3><b>Role-Based Access</b><br><sub>Admin, Dispatcher and Viewer roles</sub></td>
</tr>
</table>

---

## ✨ Features

### 🚨 Dispatch & Emergency Handling
- **Severity-ordered queue**: Critical → High → Medium → Low
- **Nearest eligible unit** selection with Haversine distance and ETA estimate
- **Eligibility check**: needs an *Available* ambulance **and** an *Available* assigned driver
- Full incident lifecycle: **log → dispatch → complete / cancel**
- Graceful handling when no ambulance is free
- **In-app demo alerts** and critical-incident escalation (no external messages are sent)

### 🚑 Fleet & Driver Management
- Add, edit and delete ambulances and drivers (administrators)
- Assign drivers to vehicles and update status in real time
- Status colour coding: 🟢 Available · 🔴 On Duty · 🟡 Maintenance

### 📊 Dashboard & Map
- KPI cards for total fleet, available units, active emergencies and average response time
- Auto-refreshing dashboard with live clock and fleet-status donut chart
- **Interactive OpenStreetMap view** with simulated fleet markers
- Optional **My location** control through Windows location services (permission-gated)

### 📈 Reports & Analytics
| Chart | Type | Insight |
|-------|------|---------|
| Severity Distribution | Pie + Bar | Emergency count by severity |
| Monthly Trend | Line | Volume over the last 12 months |
| Ambulance Utilization | Horizontal Bar | Dispatches per unit |
| Response Time by Severity | Bar | Average minutes vs. a 10-minute target |

- **Aggregate CSV export** for further analysis

### 🔐 Security & Data
- Salted **PBKDF2** password hashes; legacy SHA-256 hashes upgrade automatically at login
- **Parameterized SQL** everywhere (no string-built queries)
- Role-checked write operations in a dedicated service layer
- Versioned schema (`PRAGMA user_version`) with migrations
- Administrator **database backup / restore**
- Audit trail in `activity_log`

---

## 📸 Screenshots

<div align="center">
  <table>
    <tr>
      <td><img src="screenshots/1.png" width="280"></td>
      <td><img src="screenshots/2.png" width="280"></td>
      <td><img src="screenshots/3.png" width="280"></td>
    </tr>
    <tr>
      <td><img src="screenshots/4.png" width="280"></td>
      <td><img src="screenshots/5.png" width="280"></td>
      <td><img src="screenshots/6.png" width="280"></td>
    </tr>
    <tr>
      <td><img src="screenshots/7.png" width="280"></td>
      <td><img src="screenshots/8.png" width="280"></td>
      <td><img src="screenshots/9.png" width="280"></td>
    </tr>
    <tr>
      <td><img src="screenshots/10.png" width="280"></td>
      <td><img src="screenshots/11.png" width="280"></td>
      <td><img src="screenshots/12.png" width="280"></td>
    </tr>
    <tr>
      <td><img src="screenshots/13.png" width="280"></td>
      <td><img src="screenshots/14.png" width="280"></td>
      <td><img src="screenshots/15.png" width="280"></td>
    </tr>
    <tr>
      <td><img src="screenshots/16.png" width="280"></td>
      <td><img src="screenshots/17.png" width="280"></td>
      <td><img src="screenshots/18.png" width="280"></td>
    </tr>
  </table>
</div>

---

## 🚀 Quick Start

### Prerequisites
- Python **3.8+**
- `pip`

### Install and run

```bash
# 1. Clone the repository
git clone https://github.com/Mithun0017/ambulance-dispatch-system.git
cd ambulance-dispatch-system

# 2. (Recommended) create a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Launch
python main.py
```

On a fresh install, `database/dispatch.db` is created automatically with demo data. Seeding runs **only when the database file is new**; existing databases are never reset or topped up.

### 🔑 Demo credentials

| Role | Username | Password | Can do |
|------|----------|----------|--------|
| 👑 Admin | `admin` | `admin123` | Everything, including fleet CRUD and backup/restore |
| 📡 Dispatcher | `dispatcher` | `dispatch123` | Log, dispatch, complete and cancel incidents |
| 👁 Viewer | `viewer` | `viewer123` | Read-only dashboards, map and reports |

---

## 🧠 How Dispatch Works

1. **Severity-ordered queue**: Critical, High, Medium, then Low incidents
2. **Haversine formula**: great-circle distance between stored coordinates

   ```
   a = sin²(Δφ/2) + cos φ₁ · cos φ₂ · sin²(Δλ/2)
   d = 2R · atan2(√a, √(1−a))        R = 6371 km
   ```
3. **Eligible unit check**: an Available ambulance with an Available assigned driver
4. **ETA estimate**: distance at a fixed 60 km/h assumption, not live traffic or routing

---

## 🏗️ Architecture

A layered, MVC-style design keeps UI, business rules and persistence cleanly separated.

### Project structure

```text
ambulance_dispatch_system/
│
├── main.py                       # App entry point
├── requirements.txt
├── requirements-build.txt        # Optional Windows packaging dependency
├── build_windows.ps1             # PyInstaller build script
├── README.md
│
├── database/
│   ├── __init__.py
│   ├── schema.sql                # SQLite DDL for all tables
│   └── db_manager.py             # Persistence, migration, backup
│
├── models/
│   ├── __init__.py
│   ├── ambulance.py              # Ambulance dataclass + helpers
│   ├── driver.py                 # Driver dataclass + helpers
│   └── emergency.py              # Emergency dataclass + severity logic
│
├── services/
│   ├── __init__.py
│   ├── dispatch_engine.py        # Haversine + dispatch algorithm
│   ├── analytics_service.py      # KPIs + chart data
│   ├── operations_service.py     # Role-checked write operations
│   └── permissions.py            # Role rules
│
├── ui/
│   ├── __init__.py
│   ├── styles.py                 # Centralised light-theme design system
│   ├── login_window.py           # Frameless login dialog
│   ├── main_window.py            # Shell: sidebar + QStackedWidget
│   ├── dashboard.py              # KPI cards + fleet donut + live table
│   ├── ambulance_management.py   # CRUD for ambulances and drivers
│   ├── emergency_panel.py        # Emergency logging + dispatch
│   ├── reports_window.py         # Embedded Matplotlib charts
│   └── map_panel.py              # OpenStreetMap + optional device location
│
├── tests/
│   └── test_dispatch_database.py
│
└── screenshots/
```

---

## 🛠 Tech Stack

| Layer | Technology |
|-------|------------|
| Language | Python 3.8+ |
| GUI | PyQt5 |
| Database | SQLite (parameterized queries, versioned schema) |
| Charts | Matplotlib embedded via `FigureCanvasQTAgg` |
| Maps | OpenStreetMap tiles |
| Security | PBKDF2 password hashing (`hashlib`) |
| Packaging | PyInstaller (Windows, optional) |

---

## 🧪 Testing

Run the focused checks with:

```bash
python -m unittest discover -s tests -v
```

### Suggested walkthrough

1. **Log a Critical emergency**: Emergency Panel → New Emergency → Critical → Auto-Dispatch
2. **Check the chosen unit**: note which ambulance was picked and its ETA
3. **Complete the emergency**: watch the ambulance return to *Available*
4. **Open the Fleet Map**: see simulated markers move as the dashboard refreshes
5. **Explore analytics**: Reports tab → all four charts, then export the CSV
6. **Try different roles**: log in as `viewer` and notice write actions are blocked

---

## 📦 Windows Packaging

```powershell
pip install -r requirements-build.txt
.\build_windows.ps1
```

The executable is written to `dist\AmbulanceDispatchDemo`. Packaged builds store the database under `%LOCALAPPDATA%\AmbulanceDispatchDemo`.

---

## 👨‍💻 Author

<div align="center">

**Mithun**

[![GitHub](https://img.shields.io/badge/GitHub-Mithun0017-181717?style=for-the-badge&logo=github)](https://github.com/Mithun0017)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Mithun0017-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/Mithun0017)
[![Email](https://img.shields.io/badge/Email-mithun200617@gmail.com-EA4335?style=for-the-badge&logo=gmail&logoColor=white)](mailto:mithun200617@gmail.com)

*Built as a portfolio piece to demonstrate desktop UI, persistence, dispatch workflow and reporting.*

⭐ If you found this project useful, consider giving it a star!

</div>
