-- AquaTrack Database Schema
-- Version: 1.0
-- Description: Schema for storing sensor telemetry and system settings.

-- Create Database if not exists (Requires root or high-privilege user)
CREATE DATABASE IF NOT EXISTS aqua_db;
USE aqua_db;

-- 1. Sensor Logs Table
-- Stores time-series data from DHT11 and Water Level sensors.
CREATE TABLE IF NOT EXISTS sensor_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    temperature FLOAT COMMENT 'Celsius',
    humidity FLOAT COMMENT 'Percentage',
    water_level INT COMMENT 'Analog raw value (0-1023)',
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 2. System Settings Table
-- Stores operational thresholds and manual override states.
CREATE TABLE IF NOT EXISTS system_settings (
    id INT PRIMARY KEY,
    temp_min FLOAT DEFAULT 22.0,
    temp_max FLOAT DEFAULT 28.0,
    chart_min FLOAT DEFAULT 20.0,
    chart_max FLOAT DEFAULT 35.0,
    water_threshold INT DEFAULT 100,
    manual_mode BOOLEAN DEFAULT FALSE,
    manual_led BOOLEAN DEFAULT FALSE,
    manual_buzzer BOOLEAN DEFAULT FALSE,
    dht_status BOOLEAN DEFAULT TRUE,
    water_status BOOLEAN DEFAULT TRUE,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 3. Incident Logs Table
-- Stores system events, alerts, and overrides.
CREATE TABLE IF NOT EXISTS incident_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    type VARCHAR(50) NOT NULL COMMENT 'alert, system, hardware',
    severity VARCHAR(20) NOT NULL COMMENT 'low, medium, high',
    message TEXT NOT NULL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 4. Telegram Admins Table
-- Stores chat IDs that are allowed to control the system remotely.
CREATE TABLE IF NOT EXISTS telegram_admins (
    chat_id VARCHAR(64) PRIMARY KEY,
    approved_by VARCHAR(64) NOT NULL,
    approved_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 5. Telegram Approval PINs Table
-- Stores short-lived approval challenges created by the primary admin.
CREATE TABLE IF NOT EXISTS telegram_approval_pins (
    chat_id VARCHAR(64) PRIMARY KEY,
    pin VARCHAR(6) NOT NULL,
    created_by VARCHAR(64) NOT NULL,
    expires_at DATETIME NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- Initialize default settings row
INSERT IGNORE INTO system_settings (id, temp_min, temp_max, chart_min, chart_max, water_threshold) 
VALUES (1, 22.0, 28.0, 20.0, 35.0, 100);
