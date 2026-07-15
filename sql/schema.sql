-- =====================================================
-- 高校综合信息管理系统数据库脚本
-- 数据库：campus
-- 字符集：utf8mb4
-- =====================================================

CREATE DATABASE IF NOT EXISTS `campus`
DEFAULT CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE `campus`;

-- =====================================================
-- 1. 学院表
-- =====================================================
CREATE TABLE IF NOT EXISTS `college` (
  `college_id` INT NOT NULL AUTO_INCREMENT COMMENT '学院ID',
  `college_code` VARCHAR(20) NOT NULL COMMENT '学院编码',
  `college_name` VARCHAR(100) NOT NULL COMMENT '学院名称',
  `dean_name` VARCHAR(50) DEFAULT NULL COMMENT '院长姓名',
  `phone` VARCHAR(20) DEFAULT NULL COMMENT '联系电话',
  `address` VARCHAR(200) DEFAULT NULL COMMENT '办公地址',
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`college_id`),
  UNIQUE KEY `uk_college_code` (`college_code`),
  KEY `idx_college_name` (`college_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='学院表';

-- =====================================================
-- 2. 宿舍表
-- =====================================================
CREATE TABLE IF NOT EXISTS `dormitory` (
  `dorm_id` INT NOT NULL AUTO_INCREMENT COMMENT '宿舍ID',
  `dorm_no` VARCHAR(20) NOT NULL COMMENT '宿舍号',
  `building_no` VARCHAR(20) NOT NULL COMMENT '楼栋号',
  `floor` INT NOT NULL COMMENT '楼层',
  `capacity` INT NOT NULL DEFAULT 4 COMMENT '容纳人数',
  `gender_limit` TINYINT DEFAULT NULL COMMENT '性别限制：1-男，2-女，NULL-混合',
  `college_id` INT DEFAULT NULL COMMENT '分配学院ID',
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`dorm_id`),
  UNIQUE KEY `uk_dorm_no` (`dorm_no`),
  KEY `idx_dorm_college` (`college_id`),
  KEY `idx_dorm_building` (`building_no`, `floor`),
  CONSTRAINT `fk_dorm_college` FOREIGN KEY (`college_id`)
    REFERENCES `college` (`college_id`)
    ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='宿舍表';

-- =====================================================
-- 3. 学生表
-- =====================================================
CREATE TABLE IF NOT EXISTS `student` (
  `student_id` INT NOT NULL AUTO_INCREMENT COMMENT '学生ID',
  `student_no` VARCHAR(20) NOT NULL COMMENT '学号',
  `student_name` VARCHAR(50) NOT NULL COMMENT '学生姓名',
  `gender` TINYINT NOT NULL DEFAULT 1 COMMENT '性别：1-男，2-女',
  `birth_date` DATE DEFAULT NULL COMMENT '出生日期',
  `enrollment_year` YEAR NOT NULL COMMENT '入学年份',
  `class_name` VARCHAR(50) DEFAULT NULL COMMENT '班级名称',
  `phone` VARCHAR(20) DEFAULT NULL COMMENT '联系电话',
  `email` VARCHAR(100) DEFAULT NULL COMMENT '电子邮箱',
  `college_id` INT NOT NULL COMMENT '所属学院ID',
  `dorm_id` INT DEFAULT NULL COMMENT '宿舍ID',
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`student_id`),
  UNIQUE KEY `uk_student_no` (`student_no`),
  KEY `idx_student_name` (`student_name`),
  KEY `idx_student_college` (`college_id`),
  KEY `idx_student_dorm` (`dorm_id`),
  KEY `idx_student_enrollment` (`enrollment_year`, `college_id`),
  CONSTRAINT `fk_student_college` FOREIGN KEY (`college_id`)
    REFERENCES `college` (`college_id`)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT `fk_student_dorm` FOREIGN KEY (`dorm_id`)
    REFERENCES `dormitory` (`dorm_id`)
    ON UPDATE CASCADE ON DELETE SET NULL,
  CONSTRAINT `chk_student_gender` CHECK (`gender` IN (1, 2))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='学生表';

-- =====================================================
-- 4. 课程表
-- =====================================================
CREATE TABLE IF NOT EXISTS `course` (
  `course_id` INT NOT NULL AUTO_INCREMENT COMMENT '课程ID',
  `course_no` VARCHAR(20) NOT NULL COMMENT '课程编号',
  `course_name` VARCHAR(100) NOT NULL COMMENT '课程名称',
  `credits` DECIMAL(3,1) NOT NULL COMMENT '学分',
  `course_hours` INT NOT NULL COMMENT '学时',
  `course_type` TINYINT NOT NULL DEFAULT 1 COMMENT '课程类型：1-必修，2-选修',
  `teacher_name` VARCHAR(50) DEFAULT NULL COMMENT '授课教师姓名（冗余字段）',
  `college_id` INT DEFAULT NULL COMMENT '开课学院ID（公共课程可为空）',
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`course_id`),
  UNIQUE KEY `uk_course_no` (`course_no`),
  KEY `idx_course_name` (`course_name`),
  KEY `idx_course_college` (`college_id`),
  KEY `idx_course_type` (`course_type`),
  CONSTRAINT `fk_course_college` FOREIGN KEY (`college_id`)
    REFERENCES `college` (`college_id`)
    ON UPDATE CASCADE ON DELETE SET NULL,
  CONSTRAINT `chk_course_type` CHECK (`course_type` IN (1, 2)),
  CONSTRAINT `chk_credits` CHECK (`credits` > 0 AND `credits` <= 10),
  CONSTRAINT `chk_course_hours` CHECK (`course_hours` > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='课程表';

-- =====================================================
-- 5. 选课表（关联表）
-- =====================================================
CREATE TABLE IF NOT EXISTS `student_course` (
  `id` INT NOT NULL AUTO_INCREMENT COMMENT '记录ID',
  `student_id` INT NOT NULL COMMENT '学生ID',
  `course_id` INT NOT NULL COMMENT '课程ID',
  `score` DECIMAL(5,2) DEFAULT NULL COMMENT '成绩',
  `semester` VARCHAR(20) NOT NULL COMMENT '学期（格式：2024-1）',
  `enroll_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '选课时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_student_course_semester` (`student_id`, `course_id`, `semester`),
  KEY `idx_sc_student` (`student_id`),
  KEY `idx_sc_course` (`course_id`),
  KEY `idx_sc_semester` (`semester`),
  KEY `idx_sc_score` (`score`),
  CONSTRAINT `fk_sc_student` FOREIGN KEY (`student_id`)
    REFERENCES `student` (`student_id`)
    ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT `fk_sc_course` FOREIGN KEY (`course_id`)
    REFERENCES `course` (`course_id`)
    ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT `chk_score` CHECK (`score` IS NULL OR (`score` >= 0 AND `score` <= 100))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='选课表';

-- =====================================================
-- 6. 教师表
-- =====================================================
CREATE TABLE IF NOT EXISTS `teacher` (
  `teacher_id` INT NOT NULL AUTO_INCREMENT COMMENT '教师ID',
  `name` VARCHAR(50) NOT NULL COMMENT '教师姓名',
  `title` VARCHAR(30) NOT NULL COMMENT '职称（教授/副教授/讲师/助教）',
  `phone` VARCHAR(20) DEFAULT NULL COMMENT '联系电话',
  `email` VARCHAR(100) DEFAULT NULL COMMENT '电子邮箱',
  `college_id` INT NOT NULL COMMENT '所属学院ID',
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`teacher_id`),
  KEY `idx_teacher_name` (`name`),
  KEY `idx_teacher_title` (`title`),
  KEY `idx_teacher_college` (`college_id`),
  CONSTRAINT `fk_teacher_college` FOREIGN KEY (`college_id`)
    REFERENCES `college` (`college_id`)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT `chk_teacher_title` CHECK (`title` IN ('教授', '副教授', '讲师', '助教'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='教师表';

-- =====================================================
-- 7. 教室表
-- =====================================================
CREATE TABLE IF NOT EXISTS `classroom` (
  `classroom_id` INT NOT NULL AUTO_INCREMENT COMMENT '教室ID',
  `building` VARCHAR(50) NOT NULL COMMENT '教学楼',
  `room_no` VARCHAR(20) NOT NULL COMMENT '教室编号',
  `capacity` INT NOT NULL COMMENT '容纳人数',
  `has_projector` TINYINT DEFAULT 1 COMMENT '是否有投影仪：1-有，0-无',
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`classroom_id`),
  UNIQUE KEY `uk_building_room` (`building`, `room_no`),
  KEY `idx_classroom_building` (`building`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='教室表';

-- 修改 course 表，添加 classroom_id 外键（如果已存在则跳过）
-- ALTER TABLE `course`
-- ADD COLUMN `classroom_id` INT DEFAULT NULL COMMENT '上课教室ID';

-- ALTER TABLE `course`
-- ADD CONSTRAINT `fk_course_classroom`
-- FOREIGN KEY (`classroom_id`) REFERENCES `classroom` (`classroom_id`)
-- ON UPDATE CASCADE ON DELETE SET NULL;

-- CREATE INDEX `idx_course_classroom` ON `course` (`classroom_id`);

-- =====================================================
-- 8. 索引优化（如果索引已存在，跳过）
-- =====================================================

-- 按学院查学生（学院+年级组合查询）
-- CREATE INDEX `idx_student_college_year` ON `student`(`college_id`, `enrollment_year`);

-- 按学号查成绩（覆盖索引，避免回表）
-- CREATE INDEX `idx_sc_student_cover` ON `student_course`(`student_id`, `score`, `semester`);

-- 按宿舍查学生（宿舍学生列表查询）
-- CREATE INDEX `idx_student_dorm_detail` ON `student`(`dorm_id`, `student_no`, `student_name`);

-- 按学期查选课记录
-- CREATE INDEX `idx_sc_semester_course` ON `student_course`(`semester`, `course_id`);

-- 按课程查选课学生
-- CREATE INDEX `idx_sc_course_student` ON `student_course`(`course_id`, `student_id`);

-- =====================================================
-- 9. 视图
-- =====================================================

-- 学生详细信息视图
CREATE OR REPLACE VIEW `v_student_detail` AS
SELECT
    s.student_id,
    s.student_no,
    s.student_name,
    s.gender,
    CASE s.gender WHEN 1 THEN '男' WHEN 2 THEN '女' END AS gender_name,
    s.birth_date,
    s.enrollment_year,
    s.class_name,
    s.phone,
    s.email,
    s.college_id,
    s.dorm_id,
    c.college_name,
    d.dorm_no,
    d.building_no
FROM student s
LEFT JOIN college c ON s.college_id = c.college_id
LEFT JOIN dormitory d ON s.dorm_id = d.dorm_id;

-- 学生成绩视图
CREATE OR REPLACE VIEW `v_student_score` AS
SELECT
    s.student_no,
    s.student_name,
    c.college_name,
    co.course_no,
    co.course_name,
    co.credits,
    sc.semester,
    sc.score
FROM student_course sc
INNER JOIN student s ON sc.student_id = s.student_id
INNER JOIN course co ON sc.course_id = co.course_id
INNER JOIN college c ON s.college_id = c.college_id;
