USE Day17DB;
GO
IF OBJECT_ID('dbo.vw_learner_progress','V') IS NOT NULL DROP VIEW dbo.vw_learner_progress;
IF OBJECT_ID('dbo.Learners','U') IS NOT NULL DROP TABLE dbo.Learners;
GO
CREATE TABLE Learners(
 learner_id INT PRIMARY KEY, learner_name VARCHAR(100),
 course_name VARCHAR(100), progress INT CHECK(progress BETWEEN 0 AND 100)
);
INSERT INTO Learners VALUES
(1,'Asha','Python',80),(2,'Bala','SQL',65),(3,'Charan','MongoDB',90);
GO
CREATE VIEW vw_learner_progress AS
 SELECT learner_id,learner_name,course_name,progress FROM Learners;
GO
