-- 数据库初始化脚本
-- 创建测试数据库
CREATE DATABASE IF NOT EXISTS varview_test;
GRANT ALL PRIVILEGES ON varview_test.* TO 'varview'@'%';
FLUSH PRIVILEGES;

-- 设置时区支持
SET GLOBAL time_zone = '+8:00';
SET time_zone = '+8:00';