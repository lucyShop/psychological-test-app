-- 创建数据库
CREATE DATABASE IF NOT EXISTS psychological_tests;
USE psychological_tests;

-- 测试分类表
CREATE TABLE test_categories (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 心理测试表
CREATE TABLE psychological_tests (
    id INT PRIMARY KEY AUTO_INCREMENT,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    category_id INT,
    questions_count INT DEFAULT 0,
    estimated_time INT, -- 预估时间（分钟）
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (category_id) REFERENCES test_categories(id) ON DELETE SET NULL
);

-- 问题表
CREATE TABLE questions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    test_id INT NOT NULL,
    question_text TEXT NOT NULL,
    question_type ENUM('single_choice', 'multiple_choice', 'scale') DEFAULT 'single_choice',
    question_order INT,
    FOREIGN KEY (test_id) REFERENCES psychological_tests(id) ON DELETE CASCADE
);

-- 选项表（针对选择题）
CREATE TABLE options (
    id INT PRIMARY KEY AUTO_INCREMENT,
    question_id INT NOT NULL,
    option_text VARCHAR(500) NOT NULL,
    score_value INT NOT NULL DEFAULT 0,
    option_order INT,
    FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE
);

-- 量表选项（针对量表题）
CREATE TABLE scale_options (
    id INT PRIMARY KEY AUTO_INCREMENT,
    question_id INT NOT NULL,
    min_value INT DEFAULT 1,
    max_value INT DEFAULT 5,
    min_label VARCHAR(100),
    max_label VARCHAR(100),
    FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE
);

-- 测试结果类型表
CREATE TABLE result_types (
    id INT PRIMARY KEY AUTO_INCREMENT,
    test_id INT NOT NULL,
    type_name VARCHAR(100) NOT NULL,
    min_score INT NOT NULL,
    max_score INT NOT NULL,
    description TEXT NOT NULL,
    recommendation TEXT,
    FOREIGN KEY (test_id) REFERENCES psychological_tests(id) ON DELETE CASCADE
);

-- 用户测试记录表
CREATE TABLE user_tests (
    id INT PRIMARY KEY AUTO_INCREMENT,
    test_id INT NOT NULL,
    user_session_id VARCHAR(100),
    total_score INT,
    result_type_id INT,
    completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (test_id) REFERENCES psychological_tests(id) ON DELETE CASCADE,
    FOREIGN KEY (result_type_id) REFERENCES result_types(id) ON DELETE SET NULL
);

-- 用户答案表
CREATE TABLE user_answers (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_test_id INT NOT NULL,
    question_id INT NOT NULL,
    option_id INT, -- 选择题的答案
    scale_value INT, -- 量表题的答案
    score INT NOT NULL,
    FOREIGN KEY (user_test_id) REFERENCES user_tests(id) ON DELETE CASCADE,
    FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE,
    FOREIGN KEY (option_id) REFERENCES options(id) ON DELETE SET NULL
);

-- 插入示例分类
INSERT INTO test_categories (name, description) VALUES
('性格测试', '了解个人性格特征和行为倾向'),
('情绪评估', '评估当前情绪状态和心理状况'),
('职业倾向', '探索职业兴趣和适合的工作方向'),
('人际关系', '了解人际交往模式和沟通风格');

-- 插入示例测试（MBTI简化版）
INSERT INTO psychological_tests (title, description, category_id, questions_count, estimated_time) VALUES
('MBTI性格类型测试', '迈尔斯-布里格斯类型指标，帮助您了解自己的性格类型', 1, 20, 10),
('抑郁自评量表', '评估近期抑郁情绪状态', 2, 10, 5),
('霍兰德职业兴趣测试', '探索适合的职业方向', 3, 15, 8);


-- 在MySQL中运行
USE psychological_tests;

-- 检查是否有测试数据
SELECT * FROM psychological_tests;

-- 检查是否有问题
SELECT * FROM questions WHERE test_id = 1;

-- 检查是否有选项
SELECT * FROM options WHERE question_id IN (SELECT id FROM questions WHERE test_id = 1);

-- 如果没有数据，插入示例数据
-- 插入MBTI测试的示例问题
INSERT INTO questions (test_id, question_text, question_type, question_order) VALUES
(1, '在社交场合中，您通常：', 'single_choice', 1),
(1, '您更倾向于：', 'single_choice', 2),
(1, '当学习新东西时，您更喜欢：', 'single_choice', 3),
(1, '做决策时，您更注重：', 'single_choice', 4),
(1, '您的工作风格更偏向：', 'single_choice', 5);

-- 为第一个问题插入选项
INSERT INTO options (question_id, option_text, score_value, option_order) VALUES
(1, '主动与人交谈，认识新朋友', 2, 1),
(1, '等待别人先开口，比较被动', 1, 2),
(1, '只和熟悉的人交流', 0, 3),
(1, '尽量避开社交场合', -1, 4);

-- 为第二个问题插入选项
INSERT INTO options (question_id, option_text, score_value, option_order) VALUES
(2, '具体的事实和细节', 1, 1),
(2, '总体的概念和可能性', 2, 2),
(2, '实用的应用', 1, 3),
(2, '深层的意义', 2, 4);

-- 为第三个问题插入选项
INSERT INTO options (question_id, option_text, score_value, option_order) VALUES
(3, '自己阅读和实践', 2, 1),
(3, '听别人讲解和指导', 1, 2),
(3, '通过讨论学习', 1, 3),
(3, '观察他人怎么做', 0, 4);

-- 插入结果类型
INSERT INTO result_types (test_id, type_name, min_score, max_score, description, recommendation) VALUES
(1, '外向型(E)', 8, 10, '您是一个外向的人，喜欢社交，从与他人互动中获得能量。', '多参与团队活动，发挥您的社交优势。'),
(1, '中间型', 5, 7, '您在外向和内向之间比较平衡，能够适应不同的社交环境。', '根据情况灵活调整自己的社交方式。'),
(1, '内向型(I)', 0, 4, '您是一个内向的人，喜欢独处，从内部反思中获得能量。', '给自己足够的独处时间来充电。');


-- 用户表
CREATE TABLE users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('user', 'admin') DEFAULT 'user',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP NULL
);

-- 在 user_tests 表中添加 user_id 字段
ALTER TABLE user_tests ADD COLUMN user_id INT;
ALTER TABLE user_tests ADD FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL;


