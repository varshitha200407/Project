-- MySQL schema for Placement Management System
DROP DATABASE IF EXISTS placement_system;
CREATE DATABASE placement_system;
USE placement_system;

CREATE TABLE Student (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  email VARCHAR(255) UNIQUE NOT NULL,
  password VARCHAR(255) NOT NULL
);

CREATE TABLE Admin (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(100) UNIQUE NOT NULL,
  password VARCHAR(255) NOT NULL
);

CREATE TABLE Company (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  email VARCHAR(255) UNIQUE NOT NULL,
  website VARCHAR(255),
  location VARCHAR(255),
  hr_name VARCHAR(255),
  hr_email VARCHAR(255),
  hr_phone VARCHAR(50),
  password VARCHAR(255),
  status ENUM('Pending','Approved','Rejected') DEFAULT 'Pending',
  trust_score INT DEFAULT 0
);

CREATE TABLE Job (
  id INT AUTO_INCREMENT PRIMARY KEY,
  company_id INT NOT NULL,
  role VARCHAR(255) NOT NULL,
  salary VARCHAR(255),
  eligibility_cgpa DECIMAL(3,2),
  FOREIGN KEY (company_id) REFERENCES Company(id) ON DELETE CASCADE
);

CREATE TABLE Application (
  id INT AUTO_INCREMENT PRIMARY KEY,
  student_id INT NOT NULL,
  job_id INT NOT NULL,
  status VARCHAR(50) DEFAULT 'Applied',
  applied_at DATETIME,
  FOREIGN KEY (student_id) REFERENCES Student(id) ON DELETE CASCADE,
  FOREIGN KEY (job_id) REFERENCES Job(id) ON DELETE CASCADE
);

-- sample admin
INSERT INTO Admin (username,password) VALUES ('admin','adminpass');

-- sample company (pending)
INSERT INTO Company (name,email,website,location,hr_name,hr_email,hr_phone,password,status,trust_score) VALUES
('ACME Corp','contact@acme.com','acme.com','City','Alice','hr@acme.com','+123456789',NULL,'Pending',70);

-- sample student
INSERT INTO Student (name,email,password) VALUES ('John Doe','john@example.com','password');

-- after approval, an admin can add jobs
