-- Database initialization script
-- Create test database
CREATE DATABASE IF NOT EXISTS varview_test;
GRANT ALL PRIVILEGES ON varview_test.* TO 'varview'@'%';
FLUSH PRIVILEGES;

-- Set timezone support
SET GLOBAL time_zone = '+8:00';
SET time_zone = '+8:00';