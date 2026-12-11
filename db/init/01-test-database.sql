-- Run by the MariaDB image on first start: creates the separate database the tests use.
-- The names match DB_NAME and DB_USER in .env.example.
CREATE DATABASE IF NOT EXISTS class_booking_test;
GRANT ALL PRIVILEGES ON class_booking_test.* TO 'app'@'%';
