# Batch-Nov-2026-01: Patient scheduling & appointment management

> HC-CP-01



### Setup

1. Install the project dependencies from the repository root:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Start MySQL 8.0.16 or later, then create a database and application user:

   ```sql
   CREATE DATABASE scheduling CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'scheduling_app'@'localhost' IDENTIFIED BY 'replace-this-password';
   GRANT SELECT, INSERT, UPDATE ON scheduling.* TO 'scheduling_app'@'localhost';
   ```

3. Initialize:

   ```powershell
   mysql -u root -p 
   ```

# Problem Statement

Appointment booking is fragmented across phone, walk-in and portal channels, with no single view of
provider availability. Overbooking, double-booking and high no-show rates waste clinician capacity and delay
care.


