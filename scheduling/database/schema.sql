CREATE DATABASE IF NOT EXISTS scheduling
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE scheduling;
-- patient table
CREATE TABLE patient (
    patient_id VARCHAR(64) PRIMARY KEY,
    mrn VARCHAR(50) UNIQUE,
    full_name VARCHAR(150) NOT NULL,
    dob DATE,
    mobile_e164 VARCHAR(20),
    email VARCHAR(150),
    consent_sms BOOLEAN DEFAULT FALSE,
    consent_email BOOLEAN DEFAULT FALSE,
    no_show_count_12m INT DEFAULT 0
);
-- provider table
CREATE TABLE provider (
    provider_id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    specialty VARCHAR(100),
    clinic_id VARCHAR(64),
    active BOOLEAN DEFAULT TRUE
);
-- schedule template
CREATE TABLE schedule_template (
    template_id VARCHAR(64) PRIMARY KEY,
    provider_id VARCHAR(64),
    weekday INT,
    start_time TIME,
    end_time TIME,
    slot_minutes INT,
    effective_from DATE,
    effective_to DATE,

    FOREIGN KEY (provider_id)
    REFERENCES provider(provider_id)
);
-- slot
CREATE TABLE slot (
    slot_id VARCHAR(64) PRIMARY KEY,
    provider_id VARCHAR(64),
    start_at DATETIME(6),
    end_at DATETIME(6),
    status VARCHAR(30) DEFAULT 'open',

    UNIQUE (provider_id, start_at),

    FOREIGN KEY (provider_id)
    REFERENCES provider(provider_id)
);
-- appointment
CREATE TABLE appointment (
    appt_id VARCHAR(64) PRIMARY KEY,
    slot_id VARCHAR(64) UNIQUE,
    patient_id VARCHAR(64),
    type VARCHAR(30),
    status VARCHAR(30),
    channel VARCHAR(30),
    created_at DATETIME(6),
    cancelled_reason VARCHAR(100),
    idempotency_key VARCHAR(255) UNIQUE,

    FOREIGN KEY (slot_id)
    REFERENCES slot(slot_id),

    FOREIGN KEY (patient_id)
    REFERENCES patient(patient_id)
);
-- waitlist entry
CREATE TABLE waitlist_entry (
    entry_id VARCHAR(64) PRIMARY KEY,
    patient_id VARCHAR(64),
    provider_id VARCHAR(64),
    preferred_from DATETIME(6),
    preferred_to DATETIME(6),
    priority INT,
    status VARCHAR(30),
    offer_expires_at DATETIME(6),
    created_at DATETIME(6) DEFAULT CURRENT_TIMESTAMP(6),
    offered_slot_id VARCHAR(64),

    FOREIGN KEY (patient_id)
    REFERENCES patient(patient_id),

    FOREIGN KEY (provider_id)
    REFERENCES provider(provider_id),

    FOREIGN KEY (offered_slot_id)
    REFERENCES slot(slot_id)
);
-- reminders
CREATE TABLE reminders (
    reminder_id VARCHAR(64) PRIMARY KEY,
    appt_id VARCHAR(64),
    channel VARCHAR(30),
    recipient_email VARCHAR(150),
    scheduled_at DATETIME(6),
    appointment_at DATETIME(6),
    sent_at DATETIME(6),
    status VARCHAR(30) DEFAULT 'queued',
    attempts INT DEFAULT 0,
    claimed_at DATETIME(6),

    FOREIGN KEY (appt_id)
    REFERENCES appointment(appt_id)
);
-- audit logs
CREATE TABLE audit_log (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    actor VARCHAR(100),
    action VARCHAR(100),
    entity VARCHAR(100),
    entity_id VARCHAR(64),
    at DATETIME(6),
    detail JSON
);