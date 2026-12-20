-- =====================================================================
-- Patient Appointment Booking - Phase 1
-- MySQL 8.0.19+ / InnoDB / utf8mb4
--
-- Scope: local JWT users, clinics, patients, providers, slots, and
-- appointments. Waitlists, reminders, FHIR, and audit logging are
-- intentionally excluded until phase 2.
--
-- Run against a new database:
--   mysql -u root -p < scheduling_schema_phase1_mysql.sql
-- =====================================================================

-- Development initializer: recreate the database so an older UUID-based
-- schema cannot leave incompatible column types behind.
DROP DATABASE IF EXISTS scheduling_phase1;

CREATE DATABASE scheduling_phase1
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE scheduling_phase1;

SET NAMES utf8mb4 COLLATE utf8mb4_unicode_ci;
SET collation_connection = utf8mb4_unicode_ci;
SET time_zone = '+00:00';
SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;

CREATE TABLE IF NOT EXISTS app_user (
  user_id       INT UNSIGNED NOT NULL AUTO_INCREMENT,
  email         VARCHAR(254) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role          VARCHAR(10)
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL,
  is_active     TINYINT(1)   NOT NULL DEFAULT 1,
  last_login_at DATETIME(3)  NULL,
  created_at    DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  updated_at    DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3)
                              ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (user_id),
  UNIQUE KEY uq_app_user_email (email),
  UNIQUE KEY uq_app_user_role (user_id, role),
  CONSTRAINT ck_app_user_role CHECK (role IN ('admin', 'patient', 'provider'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS clinic (
  clinic_id  INT UNSIGNED NOT NULL AUTO_INCREMENT,
  code       VARCHAR(50)  NOT NULL,
  name       VARCHAR(200) NOT NULL,
  timezone   VARCHAR(64)  NOT NULL,
  active     TINYINT(1)   NOT NULL DEFAULT 1,
  created_at DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  updated_at DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3)
                          ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (clinic_id),
  UNIQUE KEY uq_clinic_code (code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS patient (
  patient_id  INT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id     INT UNSIGNED NULL,
  user_role   VARCHAR(10)
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci
    GENERATED ALWAYS AS ('patient') STORED,
  mrn         VARCHAR(64)  NOT NULL,
  full_name   VARCHAR(200) NOT NULL,
  dob         DATE         NOT NULL,
  mobile_e164 VARCHAR(16)  NOT NULL,
  email       VARCHAR(254) NULL,
  is_active   TINYINT(1)   NOT NULL DEFAULT 1,
  created_at  DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  updated_at  DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3)
                           ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (patient_id),
  UNIQUE KEY uq_patient_mrn (mrn),
  UNIQUE KEY uq_patient_user (user_id),
  CONSTRAINT fk_patient_user
    FOREIGN KEY (user_id, user_role)
    REFERENCES app_user (user_id, role),
  CONSTRAINT ck_patient_mobile
    CHECK (REGEXP_LIKE(mobile_e164, '^[+][1-9][0-9]{7,14}$')),
  CONSTRAINT ck_patient_email
    CHECK (email IS NULL OR email LIKE '_%@_%')
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS provider (
  provider_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id     INT UNSIGNED NULL,
  user_role   VARCHAR(10)
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci
    GENERATED ALWAYS AS ('provider') STORED,
  clinic_id   INT UNSIGNED NOT NULL,
  name        VARCHAR(200) NOT NULL,
  specialty   VARCHAR(100) NOT NULL,
  active      TINYINT(1)   NOT NULL DEFAULT 1,
  created_at  DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  updated_at  DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3)
                           ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (provider_id),
  UNIQUE KEY uq_provider_user (user_id),
  KEY ix_provider_clinic_specialty (clinic_id, specialty, active),
  CONSTRAINT fk_provider_user
    FOREIGN KEY (user_id, user_role)
    REFERENCES app_user (user_id, role),
  CONSTRAINT fk_provider_clinic
    FOREIGN KEY (clinic_id) REFERENCES clinic (clinic_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS slot (
  slot_id     INT UNSIGNED NOT NULL AUTO_INCREMENT,
  provider_id INT UNSIGNED NOT NULL,
  start_at    DATETIME(3) NOT NULL,
  end_at      DATETIME(3) NOT NULL,
  status      VARCHAR(10) NOT NULL DEFAULT 'open',
  created_at  DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  updated_at  DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3)
                           ON UPDATE CURRENT_TIMESTAMP(3),
  row_version INT         NOT NULL DEFAULT 1,
  PRIMARY KEY (slot_id),
  UNIQUE KEY uq_slot_provider_start (provider_id, start_at),
  UNIQUE KEY uq_slot_identity (slot_id, provider_id, start_at, end_at),
  KEY ix_slot_lookup (provider_id, status, start_at),
  CONSTRAINT fk_slot_provider
    FOREIGN KEY (provider_id) REFERENCES provider (provider_id),
  CONSTRAINT ck_slot_status
    CHECK (status IN ('open', 'booked', 'blocked')),
  CONSTRAINT ck_slot_times CHECK (end_at > start_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS appointment (
  appt_id         INT UNSIGNED NOT NULL AUTO_INCREMENT,
  slot_id         INT UNSIGNED NOT NULL,
  patient_id      INT UNSIGNED NOT NULL,
  provider_id     INT UNSIGNED NOT NULL,
  start_at        DATETIME(3)  NOT NULL,
  end_at          DATETIME(3)  NOT NULL,
  type            VARCHAR(12)  NOT NULL,
  status          VARCHAR(12)  NOT NULL DEFAULT 'booked',
  channel         VARCHAR(12)  NOT NULL,
  idempotency_key VARCHAR(128) NULL,
  rescheduled_from_appt_id INT UNSIGNED NULL,
  created_by      INT UNSIGNED NOT NULL,
  cancelled_by    INT UNSIGNED NULL,
  cancelled_reason VARCHAR(255) NULL,
  cancelled_at    DATETIME(3)  NULL,
  created_at      DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  updated_at      DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3)
                               ON UPDATE CURRENT_TIMESTAMP(3),
  row_version     INT          NOT NULL DEFAULT 1,
  live_slot_id    INT UNSIGNED
    GENERATED ALWAYS AS (IF(status <> 'cancelled', slot_id, NULL)) STORED,
  PRIMARY KEY (appt_id),
  UNIQUE KEY uq_appt_live_slot (live_slot_id),
  UNIQUE KEY uq_appt_idempotency (patient_id, idempotency_key),
  KEY ix_appt_patient_status (patient_id, status, start_at),
  KEY ix_appt_provider_status (provider_id, status, start_at),
  CONSTRAINT fk_appt_slot
    FOREIGN KEY (slot_id, provider_id, start_at, end_at)
    REFERENCES slot (slot_id, provider_id, start_at, end_at),
  CONSTRAINT fk_appt_patient
    FOREIGN KEY (patient_id) REFERENCES patient (patient_id),
  CONSTRAINT fk_appt_created_by
    FOREIGN KEY (created_by) REFERENCES app_user (user_id),
  CONSTRAINT fk_appt_cancelled_by
    FOREIGN KEY (cancelled_by) REFERENCES app_user (user_id),
  CONSTRAINT fk_appt_rescheduled_from
    FOREIGN KEY (rescheduled_from_appt_id) REFERENCES appointment (appt_id),
  CONSTRAINT ck_appt_type
    CHECK (type IN ('new', 'follow_up', 'procedure')),
  CONSTRAINT ck_appt_status
    CHECK (status IN ('booked', 'completed', 'cancelled')),
  CONSTRAINT ck_appt_channel
    CHECK (channel IN ('web', 'mobile_app', 'call_centre', 'front_desk', 'api')),
  CONSTRAINT ck_appt_times CHECK (end_at > start_at),
  CONSTRAINT ck_appt_cancelled
    CHECK (
      (status = 'cancelled' AND cancelled_at IS NOT NULL
       AND cancelled_by IS NOT NULL)
      OR
      (status <> 'cancelled' AND cancelled_at IS NULL
       AND cancelled_by IS NULL AND cancelled_reason IS NULL)
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

DELIMITER $$

DROP PROCEDURE IF EXISTS set_actor$$
CREATE PROCEDURE set_actor(IN p_actor INT UNSIGNED)
BEGIN
  SET @app_actor_id = p_actor;
END$$

DROP PROCEDURE IF EXISTS check_slot_overlap$$
CREATE PROCEDURE check_slot_overlap(
  IN p_provider INT UNSIGNED,
  IN p_start DATETIME(3),
  IN p_end DATETIME(3),
  IN p_exclude INT UNSIGNED
)
BEGIN
  DECLARE v_count INT DEFAULT 0;
  DECLARE CONTINUE HANDLER FOR NOT FOUND SET @slot_lock_provider = NULL;

  SELECT provider_id
    INTO @slot_lock_provider
    FROM provider
   WHERE provider_id = p_provider
   FOR UPDATE;

  SELECT COUNT(*)
    INTO v_count
    FROM slot
   WHERE provider_id = p_provider
     AND slot_id <> p_exclude
     AND start_at < p_end
     AND end_at > p_start;

  IF v_count > 0 THEN
    SIGNAL SQLSTATE '45000'
      SET MYSQL_ERRNO = 51409,
          MESSAGE_TEXT = 'Slot overlaps an existing slot';
  END IF;
END$$

DROP TRIGGER IF EXISTS trg_slot_bi$$
CREATE TRIGGER trg_slot_bi
BEFORE INSERT ON slot
FOR EACH ROW
BEGIN
  CALL check_slot_overlap(
    NEW.provider_id, NEW.start_at, NEW.end_at, 0
  );
END$$

DROP TRIGGER IF EXISTS trg_slot_bu$$
CREATE TRIGGER trg_slot_bu
BEFORE UPDATE ON slot
FOR EACH ROW
BEGIN
  IF NEW.provider_id <> OLD.provider_id
     OR NEW.start_at <> OLD.start_at
     OR NEW.end_at <> OLD.end_at THEN
    CALL check_slot_overlap(
      NEW.provider_id, NEW.start_at, NEW.end_at, OLD.slot_id
    );
  END IF;
  SET NEW.row_version = OLD.row_version + 1;
END$$

DROP TRIGGER IF EXISTS trg_appt_bi$$
CREATE TRIGGER trg_appt_bi
BEFORE INSERT ON appointment
FOR EACH ROW
BEGIN
  DECLARE v_status VARCHAR(10);
  DECLARE v_provider INT UNSIGNED;
  DECLARE v_start DATETIME(3);
  DECLARE v_end DATETIME(3);
  DECLARE v_patient INT UNSIGNED;
  DECLARE v_overlap_count INT DEFAULT 0;
  DECLARE CONTINUE HANDLER FOR NOT FOUND
  BEGIN
    SET v_status = NULL;
    SET v_patient = NULL;
  END;

  SELECT status, provider_id, start_at, end_at
    INTO v_status, v_provider, v_start, v_end
    FROM slot
   WHERE slot_id = NEW.slot_id
   FOR UPDATE;

  IF v_status IS NULL THEN
    SIGNAL SQLSTATE '45000'
      SET MYSQL_ERRNO = 51404, MESSAGE_TEXT = 'Slot not found';
  END IF;
  IF v_status <> 'open' THEN
    SIGNAL SQLSTATE '45000'
      SET MYSQL_ERRNO = 51409, MESSAGE_TEXT = 'Slot is not available';
  END IF;
  IF v_start <= UTC_TIMESTAMP(3) THEN
    SIGNAL SQLSTATE '45000'
      SET MYSQL_ERRNO = 51409, MESSAGE_TEXT = 'Slot is in the past';
  END IF;

  SELECT patient_id
    INTO v_patient
    FROM patient
   WHERE patient_id = NEW.patient_id AND is_active = 1
   FOR UPDATE;

  IF v_patient IS NULL THEN
    SIGNAL SQLSTATE '45000'
      SET MYSQL_ERRNO = 51404,
          MESSAGE_TEXT = 'Patient not found or inactive';
  END IF;

  SELECT COUNT(*)
    INTO v_overlap_count
    FROM appointment
   WHERE patient_id = NEW.patient_id
     AND status <> 'cancelled'
     AND start_at < v_end
     AND end_at > v_start
   FOR UPDATE;

  IF v_overlap_count > 0 THEN
    SIGNAL SQLSTATE '45000'
      SET MYSQL_ERRNO = 51409,
          MESSAGE_TEXT = 'Patient already has an overlapping appointment';
  END IF;

  SET NEW.provider_id = v_provider;
  SET NEW.start_at = v_start;
  SET NEW.end_at = v_end;
END$$

DROP TRIGGER IF EXISTS trg_appt_ai$$
CREATE TRIGGER trg_appt_ai
AFTER INSERT ON appointment
FOR EACH ROW
BEGIN
  UPDATE slot
     SET status = 'booked'
   WHERE slot_id = NEW.slot_id;
END$$

DROP TRIGGER IF EXISTS trg_appt_bu$$
CREATE TRIGGER trg_appt_bu
BEFORE UPDATE ON appointment
FOR EACH ROW
BEGIN
  IF NEW.slot_id <> OLD.slot_id
     OR NEW.patient_id <> OLD.patient_id
     OR NEW.provider_id <> OLD.provider_id
     OR NEW.start_at <> OLD.start_at
     OR NEW.end_at <> OLD.end_at THEN
    SIGNAL SQLSTATE '45000'
      SET MYSQL_ERRNO = 51422,
          MESSAGE_TEXT = 'Slot, patient, and time are immutable';
  END IF;

  IF NEW.status <> OLD.status THEN
    IF NOT (
      (OLD.status = 'booked' AND NEW.status IN ('completed', 'cancelled'))
      OR (OLD.status = 'completed' AND NEW.status = 'cancelled')
    ) THEN
      SIGNAL SQLSTATE '45000'
        SET MYSQL_ERRNO = 51422,
            MESSAGE_TEXT = 'Invalid appointment status change';
    END IF;

    IF NEW.status = 'cancelled' THEN
      IF NEW.cancelled_at IS NULL THEN
        SET NEW.cancelled_at = UTC_TIMESTAMP(3);
      END IF;
      IF NEW.cancelled_by IS NULL THEN
        SET NEW.cancelled_by = @app_actor_id;
      END IF;
      IF NEW.cancelled_by IS NULL THEN
        SIGNAL SQLSTATE '45000'
          SET MYSQL_ERRNO = 51403,
              MESSAGE_TEXT = 'Cancellation actor is required';
      END IF;
    END IF;
  END IF;

  SET NEW.row_version = OLD.row_version + 1;
END$$

DROP TRIGGER IF EXISTS trg_appt_au$$
CREATE TRIGGER trg_appt_au
AFTER UPDATE ON appointment
FOR EACH ROW
BEGIN
  IF NEW.status = 'cancelled' AND OLD.status <> 'cancelled' THEN
    UPDATE slot
       SET status = 'open'
     WHERE slot_id = NEW.slot_id
       AND status = 'booked';
  END IF;
END$$

DROP PROCEDURE IF EXISTS book_appointment$$
CREATE PROCEDURE book_appointment(
  IN p_slot_id INT UNSIGNED,
  IN p_patient_id INT UNSIGNED,
  IN p_type VARCHAR(12),
  IN p_channel VARCHAR(12),
  IN p_idempotency_key VARCHAR(128),
  IN p_actor INT UNSIGNED,
  OUT p_appt_id INT UNSIGNED
)
main: BEGIN
  DECLARE v_status VARCHAR(10);
  DECLARE v_existing INT UNSIGNED;
  DECLARE v_active INT DEFAULT 0;

  SET p_appt_id = NULL;
  CALL set_actor(p_actor);

  BEGIN
    DECLARE CONTINUE HANDLER FOR NOT FOUND SET v_status = NULL;
    SELECT status
      INTO v_status
      FROM slot
     WHERE slot_id = p_slot_id
     FOR UPDATE;
  END;

  IF v_status IS NULL THEN
    SIGNAL SQLSTATE '45000'
      SET MYSQL_ERRNO = 51404, MESSAGE_TEXT = 'Slot not found';
  END IF;

  IF p_idempotency_key IS NOT NULL THEN
    BEGIN
      DECLARE CONTINUE HANDLER FOR NOT FOUND SET v_existing = NULL;
      SELECT appt_id
        INTO v_existing
        FROM appointment
       WHERE patient_id = p_patient_id
         AND idempotency_key = p_idempotency_key
       FOR SHARE;
    END;

    IF v_existing IS NOT NULL THEN
      SET p_appt_id = v_existing;
      LEAVE main;
    END IF;
  END IF;

  SELECT COUNT(*)
    INTO v_active
    FROM patient
   WHERE patient_id = p_patient_id AND is_active = 1;

  IF v_active = 0 THEN
    SIGNAL SQLSTATE '45000'
      SET MYSQL_ERRNO = 51404,
          MESSAGE_TEXT = 'Patient not found or inactive';
  END IF;

  IF v_status <> 'open' THEN
    SIGNAL SQLSTATE '45000'
      SET MYSQL_ERRNO = 51409, MESSAGE_TEXT = 'Slot is not available';
  END IF;

  INSERT INTO appointment (
    appt_id, slot_id, patient_id, provider_id, start_at, end_at,
    type, channel, idempotency_key, created_by
  )
  VALUES (
    NULL, p_slot_id, p_patient_id, 0, '1970-01-01', '1970-01-01',
    p_type, p_channel, p_idempotency_key, p_actor
  );
  SET p_appt_id = LAST_INSERT_ID();
END$$

DROP PROCEDURE IF EXISTS cancel_appointment$$
CREATE PROCEDURE cancel_appointment(
  IN p_appt_id INT UNSIGNED,
  IN p_reason VARCHAR(255),
  IN p_actor INT UNSIGNED
)
BEGIN
  DECLARE v_appt INT UNSIGNED;
  DECLARE CONTINUE HANDLER FOR NOT FOUND SET v_appt = NULL;

  CALL set_actor(p_actor);

  SELECT appt_id
    INTO v_appt
    FROM appointment
   WHERE appt_id = p_appt_id
     AND status = 'booked'
   FOR UPDATE;

  IF v_appt IS NULL THEN
    SIGNAL SQLSTATE '45000'
      SET MYSQL_ERRNO = 51409,
          MESSAGE_TEXT = 'Appointment not found or cannot be cancelled';
  END IF;

  UPDATE appointment
     SET status = 'cancelled',
         cancelled_reason = p_reason,
         cancelled_by = p_actor,
         cancelled_at = UTC_TIMESTAMP(3)
   WHERE appt_id = p_appt_id;
END$$

DROP PROCEDURE IF EXISTS reschedule_appointment$$
CREATE PROCEDURE reschedule_appointment(
  IN p_appt_id INT UNSIGNED,
  IN p_new_slot_id INT UNSIGNED,
  IN p_idempotency_key VARCHAR(128),
  IN p_actor INT UNSIGNED,
  OUT p_new_appt_id INT UNSIGNED
)
main: BEGIN
  DECLARE v_patient INT UNSIGNED;
  DECLARE v_status VARCHAR(12);
  DECLARE v_type VARCHAR(12);
  DECLARE v_channel VARCHAR(12);
  DECLARE v_existing INT UNSIGNED;
  DECLARE CONTINUE HANDLER FOR NOT FOUND SET v_patient = NULL;
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    ROLLBACK TO SAVEPOINT sp_reschedule;
    RESIGNAL;
  END;

  SET p_new_appt_id = NULL;
  CALL set_actor(p_actor);
  SAVEPOINT sp_reschedule;

  SELECT patient_id, status, type, channel
    INTO v_patient, v_status, v_type, v_channel
    FROM appointment
   WHERE appt_id = p_appt_id
   FOR UPDATE;

  IF v_patient IS NULL THEN
    SIGNAL SQLSTATE '45000'
      SET MYSQL_ERRNO = 51404, MESSAGE_TEXT = 'Appointment not found';
  END IF;

  IF p_idempotency_key IS NOT NULL THEN
    SELECT IFNULL(
      (
        SELECT appt_id
          FROM appointment
         WHERE patient_id = v_patient
           AND idempotency_key = p_idempotency_key
         LIMIT 1
      ),
      NULL
    ) INTO v_existing;

    IF v_existing IS NOT NULL THEN
      SET p_new_appt_id = v_existing;
      LEAVE main;
    END IF;
  END IF;

  IF v_status <> 'booked' THEN
    SIGNAL SQLSTATE '45000'
      SET MYSQL_ERRNO = 51409,
          MESSAGE_TEXT = 'Only booked appointments can be rescheduled';
  END IF;

  UPDATE appointment
     SET status = 'cancelled',
         cancelled_reason = 'rescheduled',
         cancelled_by = p_actor,
         cancelled_at = UTC_TIMESTAMP(3)
   WHERE appt_id = p_appt_id;

  CALL book_appointment(
    p_new_slot_id,
    v_patient,
    v_type,
    v_channel,
    p_idempotency_key,
    p_actor,
    p_new_appt_id
  );

  UPDATE appointment
     SET rescheduled_from_appt_id = p_appt_id
   WHERE appt_id = p_new_appt_id;
END$$

DELIMITER ;

-- ---------------------------------------------------------------------
-- Development-only sample data
--
-- Development-only users and Werkzeug scrypt password hashes.
-- Plain-text passwords are stored separately in passwords.txt.
-- ---------------------------------------------------------------------

SET @admin_id = 1;
SET @patient1_id = 2;
SET @patient2_id = 3;
SET @provider1_id = 4;
SET @provider2_id = 5;
SET @patient1_profile_id = 1;
SET @patient2_profile_id = 2;

INSERT IGNORE INTO app_user (user_id, email, password_hash, role)
VALUES
  (@admin_id, 'admin@example.test',
   'scrypt:32768:8:1$tBKbbQQ6XWoJthAS$7e775c73976e0c396615a6072dd42984fdce1c49fc51d51b41afb232104b427311fbbde7ac9be638370bdfa6474978d90d6d6d0541215f16ee08039fa07c8f9d',
   'admin'),
  (@patient1_id, 'aisha@example.test',
   'scrypt:32768:8:1$1BonYQVwFxk09PbY$dafa862ba3825239a5fb4445d409eaebbb8c6472ea1c3172e675c70c754016f38674b8e53ee50c64be90cf43e13a0a3278583bd87f4f493fbcabf79fb774aa60',
   'patient'),
  (@patient2_id, 'daniel@example.test',
   'scrypt:32768:8:1$Fh6k8HrG5cADTrPz$d02ea49f87241f5efa60d74f866d1f114a33e4e742173ba0a394da0055bf7c4943c72b073dad2627e54e6b834233bf12135848f2c40b7fb1209a07b676637b34',
   'patient'),
  (@provider1_id, 'provider1@example.test',
   'scrypt:32768:8:1$0adOdKVACcDYFKWz$b4d3e28e964b3b5cfce75afef21b7de9ea8604cd10ce79b9d3961b41b4e95e3efc04c266b740c7331eea2d90d913427012549248890ec03a0b806db053e7ea2d',
   'provider'),
  (@provider2_id, 'provider2@example.test',
   'scrypt:32768:8:1$ETFgdAc5Nv3Kt6h1$d8707d97122d24bfc59a4f491ea0c2d21aa5fce9b95fd50703c4d169fe9f82d141425e4a3a58fd9e790e9c89df1f3a0c82d2ee589eeffd6ec990f6067e565689',
   'provider');

INSERT IGNORE INTO patient (
  patient_id, user_id, mrn, full_name, dob, mobile_e164, email
)
VALUES
  (@patient1_profile_id, @patient1_id, 'MRN-100001',
   'Aisha Rahman', '1990-06-14', '+447700900101', 'aisha@example.test'),
  (@patient2_profile_id, @patient2_id, 'MRN-100002',
   'Daniel Kim', '1984-11-02', '+447700900102', 'daniel@example.test');

