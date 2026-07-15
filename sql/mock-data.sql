USE `campus`;

-- 清空现有数据
SET FOREIGN_KEY_CHECKS = 0;
TRUNCATE TABLE `student_course`;
TRUNCATE TABLE `student`;
TRUNCATE TABLE `course`;
TRUNCATE TABLE `teacher`;
TRUNCATE TABLE `classroom`;
TRUNCATE TABLE `dormitory`;
TRUNCATE TABLE `college`;

-- 重建课程表（允许 college_id 为 NULL）
DROP TABLE IF EXISTS `course`;

CREATE TABLE `course` (
  `course_id` INT NOT NULL AUTO_INCREMENT COMMENT '课程ID',
  `course_no` VARCHAR(20) NOT NULL COMMENT '课程编号',
  `course_name` VARCHAR(100) NOT NULL COMMENT '课程名称',
  `credits` DECIMAL(3,1) NOT NULL COMMENT '学分',
  `course_hours` INT NOT NULL COMMENT '学时',
  `course_type` TINYINT NOT NULL DEFAULT 1 COMMENT '课程类型：1-必修，2-选修',
  `teacher_name` VARCHAR(50) DEFAULT NULL COMMENT '授课教师',
  `college_id` INT DEFAULT NULL COMMENT '开课学院ID（公共课程可为空）',
  `classroom_id` INT DEFAULT NULL COMMENT '上课教室ID',
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`course_id`),
  UNIQUE KEY `uk_course_no` (`course_no`),
  KEY `idx_course_name` (`course_name`),
  KEY `idx_course_college` (`college_id`),
  KEY `idx_course_type` (`course_type`),
  KEY `idx_course_classroom` (`classroom_id`),
  CONSTRAINT `fk_course_college` FOREIGN KEY (`college_id`)
    REFERENCES `college` (`college_id`)
    ON UPDATE CASCADE
    ON DELETE SET NULL,
  CONSTRAINT `fk_course_classroom` FOREIGN KEY (`classroom_id`)
    REFERENCES `classroom` (`classroom_id`)
    ON UPDATE CASCADE
    ON DELETE SET NULL,
  CONSTRAINT `chk_course_type` CHECK (`course_type` IN (1, 2)),
  CONSTRAINT `chk_credits` CHECK (`credits` > 0 AND `credits` <= 10),
  CONSTRAINT `chk_course_hours` CHECK (`course_hours` > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='课程表';

SET FOREIGN_KEY_CHECKS = 1;

-- 1. 学院数据 (8条)
INSERT INTO `college` (`college_code`, `college_name`, `dean_name`, `phone`, `address`) VALUES
('CS001', '计算机科学与技术学院', '张建国', '010-82345678', '教学楼A座501'),
('MA002', '数学与统计学院', '李明华', '010-82345679', '教学楼B座301'),
('PH003', '物理与电子学院', '王志强', '010-82345680', '教学楼C座401'),
('EE004', '电子工程学院', '刘德伟', '010-82345681', '教学楼D座201'),
('CH005', '化学与材料学院', '陈晓东', '010-82345682', '实验楼A座101'),
('BI006', '生命科学学院', '赵丽萍', '010-82345683', '生物楼B座302'),
('EC007', '经济管理学院', '孙海涛', '010-82345684', '经管楼A座601'),
('AR008', '艺术与设计学院', '周美玲', '010-82345685', '艺术楼C座401');

-- 2. 宿舍数据 (10条)
INSERT INTO `dormitory` (`dorm_no`, `building_no`, `floor`, `capacity`, `gender_limit`, `college_id`) VALUES
('A101', 'A栋', 1, 4, 1, 1),
('A102', 'A栋', 1, 4, 1, 1),
('A201', 'A栋', 2, 4, 1, 1),
('B101', 'B栋', 1, 4, 2, 2),
('B102', 'B栋', 1, 4, 2, 2),
('B201', 'B栋', 2, 4, 2, 3),
('C101', 'C栋', 1, 4, 1, 4),
('C102', 'C栋', 1, 4, 1, NULL),
('D101', 'D栋', 1, 4, 2, NULL),
('D201', 'D栋', 2, 6, NULL, NULL);

-- 3. 学生数据 (20条)
INSERT INTO `student` (`student_no`, `student_name`, `gender`, `birth_date`, `enrollment_year`, `class_name`, `phone`, `email`, `college_id`, `dorm_id`) VALUES
('20240101', '张伟', 1, '2005-03-15', 2024, '计科2401', '13800100101', 'zhangwei@campus.edu', 1, 1),
('20240102', '李娜', 2, '2005-05-20', 2024, '计科2401', '13800100102', 'lina@campus.edu', 1, 4),
('20240103', '王强', 1, '2005-07-10', 2024, '计科2401', '13800100103', 'wangqiang@campus.edu', 1, 1),
('20240104', '刘洋', 1, '2005-02-28', 2024, '计科2402', '13800100104', 'liuyang@campus.edu', 1, 2),
('20240105', '陈静', 2, '2005-09-12', 2024, '计科2402', '13800100105', 'chenjing@campus.edu', 1, 5),
('20240106', '赵磊', 1, '2005-11-05', 2024, '软工2401', '13800100106', 'zhaolei@campus.edu', 1, 3),
('20240107', '孙芳', 2, '2005-04-18', 2024, '软工2401', '13800100107', 'sunfang@campus.edu', 1, 4),
('20240108', '周杰', 1, '2005-08-22', 2024, '软工2401', '13800100108', 'zhoujie@campus.edu', 1, 2),
('20240201', '吴敏', 2, '2005-06-30', 2024, '数学2401', '13800100201', 'wumin@campus.edu', 2, 5),
('20240202', '郑浩', 1, '2005-01-15', 2024, '数学2401', '13800100202', 'zhenghao@campus.edu', 2, 1),
('20240203', '冯丽', 2, '2005-10-08', 2024, '数学2401', '13800100203', 'fengli@campus.edu', 2, 6),
('20240204', '蒋涛', 1, '2005-12-25', 2024, '统计2401', '13800100204', 'jiangtao@campus.edu', 2, 2),
('20240205', '韩雪', 2, '2005-03-03', 2024, '统计2401', '13800100205', 'hanxue@campus.edu', 2, 5),
('20240206', '杨帆', 1, '2005-07-19', 2024, '统计2401', '13800100206', 'yangfan@campus.edu', 2, 3),
('20240207', '许峰', 1, '2005-09-28', 2024, '数学2402', '13800100207', 'xufeng@campus.edu', 2, 1),
('20240301', '黄蕾', 2, '2005-05-12', 2024, '物理2401', '13800100301', 'huanglei@campus.edu', 3, 6),
('20240302', '朱军', 1, '2005-08-07', 2024, '物理2401', '13800100302', 'zhujun@campus.edu', 3, 7),
('20240303', '林倩', 2, '2005-11-30', 2024, '物理2401', '13800100303', 'linqian@campus.edu', 3, 9),
('20240304', '何勇', 1, '2005-02-14', 2024, '电子2401', '13800100304', 'heyong@campus.edu', 3, 8),
('20240305', '罗丹', 2, '2005-06-21', 2024, '电子2401', '13800100305', 'luodan@campus.edu', 3, 6);

-- 4. 课程数据 (10条)
INSERT INTO `course` (`course_no`, `course_name`, `credits`, `course_hours`, `course_type`, `teacher_name`, `college_id`) VALUES
('CS101', '计算机导论', 3.0, 48, 1, '赵明教授', 1),
('CS201', '数据结构', 4.0, 64, 1, '钱伟教授', 1),
('CS301', '操作系统', 3.5, 56, 1, '孙强教授', 1),
('MA101', '高等数学', 5.0, 80, 1, '李华教授', 2),
('MA201', '线性代数', 3.0, 48, 1, '周敏教授', 2),
('MA301', '概率论与数理统计', 3.5, 56, 2, '吴强教授', 2),
('PH101', '大学物理', 4.0, 64, 1, '王刚教授', 3),
('PH201', '电路原理', 3.5, 56, 1, '刘明教授', 3),
('EE101', '电子技术基础', 4.0, 64, 1, '陈伟教授', 4),
('GE101', '大学英语', 2.0, 32, 1, '张丽教授', NULL);

-- 5. 选课数据 (67条，成绩60-100之间)
INSERT INTO `student_course` (`student_id`, `course_id`, `score`, `semester`) VALUES
(1, 1, 85.5, '2024-1'),
(1, 4, 92.0, '2024-1'),
(1, 7, 78.5, '2024-1'),
(1, 10, 88.0, '2024-1'),
(2, 1, 91.0, '2024-1'),
(2, 4, 87.5, '2024-1'),
(2, 10, 95.0, '2024-1'),
(3, 1, 76.0, '2024-1'),
(3, 2, 82.5, '2024-2'),
(3, 4, 68.0, '2024-1'),
(3, 10, 74.5, '2024-1'),
(4, 1, 88.0, '2024-1'),
(4, 2, 91.5, '2024-2'),
(4, 10, 85.0, '2024-1'),
(5, 1, 79.5, '2024-1'),
(5, 4, 86.0, '2024-1'),
(5, 10, 92.5, '2024-1'),
(6, 1, 67.0, '2024-1'),
(6, 2, 72.5, '2024-2'),
(6, 4, 63.0, '2024-1'),
(6, 10, 71.0, '2024-1'),
(7, 1, 94.0, '2024-1'),
(7, 4, 89.5, '2024-1'),
(7, 10, 96.0, '2024-1'),
(8, 1, 83.0, '2024-1'),
(8, 2, 78.5, '2024-2'),
(8, 10, 81.0, '2024-1'),
(9, 4, 95.5, '2024-1'),
(9, 5, 88.0, '2024-1'),
(9, 7, 82.5, '2024-1'),
(9, 10, 90.0, '2024-1'),
(10, 4, 73.0, '2024-1'),
(10, 5, 69.5, '2024-1'),
(10, 10, 77.0, '2024-1'),
(11, 4, 91.5, '2024-1'),
(11, 5, 94.0, '2024-1'),
(11, 10, 89.0, '2024-1'),
(12, 4, 65.0, '2024-1'),
(12, 5, 71.5, '2024-1'),
(12, 6, 78.0, '2024-2'),
(12, 10, 68.5, '2024-1'),
(13, 4, 87.0, '2024-1'),
(13, 5, 92.5, '2024-1'),
(13, 10, 93.0, '2024-1'),
(14, 4, 79.0, '2024-1'),
(14, 6, 84.5, '2024-2'),
(14, 10, 80.0, '2024-1'),
(15, 4, 82.5, '2024-1'),
(15, 5, 76.0, '2024-1'),
(15, 10, 85.5, '2024-1'),
(16, 4, 90.0, '2024-1'),
(16, 7, 86.5, '2024-1'),
(16, 8, 93.5, '2024-2'),
(16, 10, 88.0, '2024-1'),
(17, 7, 75.0, '2024-1'),
(17, 8, 81.5, '2024-2'),
(17, 10, 72.0, '2024-1'),
(18, 7, 89.5, '2024-1'),
(18, 8, 94.0, '2024-2'),
(18, 10, 91.0, '2024-1'),
(19, 7, 68.0, '2024-1'),
(19, 8, 73.5, '2024-2'),
(19, 9, 79.0, '2024-2'),
(19, 10, 70.5, '2024-1'),
(20, 7, 92.0, '2024-1'),
(20, 8, 88.5, '2024-2'),
(20, 10, 94.5, '2024-1');

-- 6. 教师数据 (5条)
INSERT INTO `teacher` (`name`, `title`, `phone`, `email`, `college_id`) VALUES
('赵明', '教授', '010-82345701', 'zhaoming@campus.edu', 1),
('李华', '教授', '010-82345702', 'lihua@campus.edu', 2),
('王刚', '教授', '010-82345703', 'wanggang@campus.edu', 3),
('陈伟', '副教授', '010-82345704', 'chenwei@campus.edu', 4),
('张丽', '副教授', '010-82345705', 'zhangli@campus.edu', 1);

-- 7. 教室数据 (8条)
INSERT INTO `classroom` (`building`, `room_no`, `capacity`, `has_projector`) VALUES
('教学楼A', '101', 120, 1),
('教学楼A', '201', 60, 1),
('教学楼A', '301', 40, 1),
('教学楼B', '101', 100, 1),
('教学楼B', '201', 80, 1),
('教学楼C', '101', 150, 1),
('实验楼', '101', 50, 1),
('实验楼', '201', 45, 0);

-- 8. 更新课程表，关联教室
UPDATE `course` SET `classroom_id` = 1 WHERE `course_no` = 'CS101';
UPDATE `course` SET `classroom_id` = 2 WHERE `course_no` = 'CS201';
UPDATE `course` SET `classroom_id` = 3 WHERE `course_no` = 'CS301';
UPDATE `course` SET `classroom_id` = 4 WHERE `course_no` = 'MA101';
UPDATE `course` SET `classroom_id` = 5 WHERE `course_no` = 'MA201';
UPDATE `course` SET `classroom_id` = 4 WHERE `course_no` = 'MA301';
UPDATE `course` SET `classroom_id` = 6 WHERE `course_no` = 'PH101';
UPDATE `course` SET `classroom_id` = 7 WHERE `course_no` = 'PH201';
UPDATE `course` SET `classroom_id` = 7 WHERE `course_no` = 'EE101';
UPDATE `course` SET `classroom_id` = 2 WHERE `course_no` = 'GE101';

-- 数据统计
SELECT '=== 数据统计 ===' AS info;
SELECT '学院' AS 表名, COUNT(*) AS 记录数 FROM college
UNION ALL SELECT '宿舍', COUNT(*) FROM dormitory
UNION ALL SELECT '学生', COUNT(*) FROM student
UNION ALL SELECT '课程', COUNT(*) FROM course
UNION ALL SELECT '选课', COUNT(*) FROM student_course
UNION ALL SELECT '教师', COUNT(*) FROM teacher
UNION ALL SELECT '教室', COUNT(*) FROM classroom;
