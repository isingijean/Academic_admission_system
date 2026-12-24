CREATE DATABASE IF NOT EXISTS rp_huye_admission;
USE rp_huye_admission;
CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(50) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('officer','admin') NOT NULL
);
CREATE TABLE IF NOT EXISTS applications (
  id INT AUTO_INCREMENT PRIMARY KEY,
  applicant_name VARCHAR(100) NOT NULL,
  applicant_ref VARCHAR(30) NOT NULL,
  marks JSON NOT NULL,
  prediction VARCHAR(60) NOT NULL,
  confidence DECIMAL(5,2) NOT NULL,
  status ENUM('Pending','Reviewed') NOT NULL DEFAULT 'Pending',
  created_by VARCHAR(50) NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  reviewed_at DATETIME NULL
);
