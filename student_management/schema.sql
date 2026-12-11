-- Student Management System schema (run automatically by the app, or manually via mysql CLI)
CREATE DATABASE IF NOT EXISTS student_management
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE student_management;

CREATE TABLE IF NOT EXISTS students (
    student_id    VARCHAR(20)      NOT NULL,
    name          VARCHAR(100)     NOT NULL,
    email         VARCHAR(120)     NOT NULL,
    phone         VARCHAR(15)      NOT NULL,
    department    VARCHAR(80)      NOT NULL,
    year          TINYINT UNSIGNED NOT NULL,
    date_of_birth DATE             NOT NULL,
    created_at    TIMESTAMP        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (student_id),
    UNIQUE KEY uq_students_email (email),
    INDEX idx_students_name (name),
    INDEX idx_students_department (department),
    CONSTRAINT chk_students_year CHECK (year BETWEEN 1 AND 4)
) ENGINE=InnoDB;
