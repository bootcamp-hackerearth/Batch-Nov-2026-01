# Batch-Nov-2026-01: Patient scheduling & appointment management

> HC-CP-01

# Problem Statement

Appointment booking is fragmented across phone, walk-in and portal channels, with no single view of
provider availability. Overbooking, double-booking and high no-show rates waste clinician capacity and delay
care.

# **Key Features**

### **Provider Schedules (F-01):**

Weekly templates, slots for the next 90 days, leave and blocked time.

### **Slot Search (F-02):**
Search open slots by specialty, clinic, date range and provider.

### **Booking (F-03):**
Book slots with an idempotency key; no double-booking.

### **Reschedule and Cancel (F-04):**
Patients can change up to 2 hours before; staff can cancel any time with a reason.

### **No-show Handling (F-05):**
Mark missed appointments; 3 no-shows in 12 months need staff confirmation.

### **Waitlist Backfill (F-06):**
Reopened slots are offered to waiting patients with a 10-minute hold.

### **Reminders (F-07):**
E-mail/SMS reminders 24 hours and 2 hours before, with patient consent.

### **FHIR Interface (F-08): **
Appointment and Slot resources in HL7 FHIR R4 (planned).

