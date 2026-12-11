-- Schema for the class booking API (MariaDB 11, InnoDB).
-- Every statement is idempotent, so `python -m scripts.migrate` can run more than once.
-- A real project would use versioned migrations instead of one file.
-- All DATETIME columns hold UTC: the app sets time_zone = '+00:00' on every connection.

CREATE TABLE IF NOT EXISTS users (
  id             INT          NOT NULL AUTO_INCREMENT PRIMARY KEY,
  -- The default collation is case-insensitive, so Jane@x.com and jane@x.com clash here too.
  email          VARCHAR(254) NOT NULL,
  full_name      VARCHAR(100) NOT NULL,
  password_hash  VARCHAR(255) NOT NULL,
  role           ENUM('member', 'coach', 'admin') NOT NULL DEFAULT 'member',
  credit_balance INT          NOT NULL DEFAULT 0,
  created_at     DATETIME(6)  NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  CONSTRAINT users_email_unique UNIQUE (email),
  CONSTRAINT users_credit_balance_not_negative CHECK (credit_balance >= 0)
) ENGINE = InnoDB;

-- Only a SHA-256 hash of each session token is stored, so a leaked table cannot be used to log in.
CREATE TABLE IF NOT EXISTS sessions (
  token_hash CHAR(64)    NOT NULL PRIMARY KEY,
  user_id    INT         NOT NULL,
  expires_at DATETIME(6) NOT NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  CONSTRAINT sessions_user_fk FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS gym_classes (
  id         INT          NOT NULL AUTO_INCREMENT PRIMARY KEY,
  title      VARCHAR(100) NOT NULL,
  coach_id   INT          NOT NULL,
  starts_at  DATETIME(6)  NOT NULL,
  capacity   INT          NOT NULL,
  created_at DATETIME(6)  NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  INDEX gym_classes_starts_at_idx (starts_at),
  CONSTRAINT gym_classes_coach_fk FOREIGN KEY (coach_id) REFERENCES users (id),
  CONSTRAINT gym_classes_capacity_positive CHECK (capacity > 0)
) ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS bookings (
  id         INT         NOT NULL AUTO_INCREMENT PRIMARY KEY,
  class_id   INT         NOT NULL,
  member_id  INT         NOT NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  -- Last line of defence against double bookings. Its index also serves lookups by class_id.
  CONSTRAINT bookings_class_member_unique UNIQUE (class_id, member_id),
  CONSTRAINT bookings_class_fk FOREIGN KEY (class_id) REFERENCES gym_classes (id) ON DELETE CASCADE,
  CONSTRAINT bookings_member_fk FOREIGN KEY (member_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE = InnoDB;
