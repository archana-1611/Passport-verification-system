-- ============================================================================
-- PASSPORT / NATIONAL ID ISSUANCE AND VERIFICATION SYSTEM
-- Module 4: Query Processing & Optimization Benchmark Script
-- ============================================================================

-- ----------------------------------------------------------------------------
-- BENCHMARK QUERY 1: AVERAGE PROCESSING TIME PER VERIFICATION STAGE
-- Goal: Calculate stage SLA duration across offices for cleared historical records.
-- ----------------------------------------------------------------------------

-- [1A] UNOPTIMIZED CANONICAL VERSION (Post-Join Filtering & Full Scans)
-- Demonstrates late filtering after expensive multi-way cartesian joins
SELECT 
    vo.OfficeName,
    va.StageName,
    COUNT(*) AS TotalCompleted,
    ROUND(AVG((julianday(va.CompletedTimestamp) - julianday(va.AssignedTimestamp)) * 24.0), 2) AS AvgProcessingHours,
    ROUND(MIN((julianday(va.CompletedTimestamp) - julianday(va.AssignedTimestamp)) * 24.0), 2) AS MinProcessingHours,
    ROUND(MAX((julianday(va.CompletedTimestamp) - julianday(va.AssignedTimestamp)) * 24.0), 2) AS MaxProcessingHours
FROM VerificationOffice vo
JOIN Application app ON vo.OfficeID = app.OfficeID
JOIN VerificationAssignment va ON app.ApplicationID = va.ApplicationID
WHERE va.StageStatus = 'CLEARED'
  AND va.CompletedTimestamp IS NOT NULL
  AND app.SubmissionTimestamp >= '2026-01-01 00:00:00'
GROUP BY vo.OfficeName, va.StageName
ORDER BY vo.OfficeName, AvgProcessingHours DESC;


-- [1B] HEURISTICALLY & COST-OPTIMIZED VERSION (Predicate & Projection Pushdown + CTE)
-- Pushes down selections on Application and VerificationAssignment prior to join
WITH FilteredApps AS (
    SELECT ApplicationID, OfficeID
    FROM Application
    WHERE SubmissionTimestamp >= '2026-01-01 00:00:00'
),
ClearedAssignments AS (
    SELECT 
        ApplicationID,
        StageName,
        ((julianday(CompletedTimestamp) - julianday(AssignedTimestamp)) * 24.0) AS DurationHours
    FROM VerificationAssignment
    WHERE StageStatus = 'CLEARED'
      AND CompletedTimestamp IS NOT NULL
)
SELECT 
    vo.OfficeName,
    ca.StageName,
    COUNT(*) AS TotalCompleted,
    ROUND(AVG(ca.DurationHours), 2) AS AvgProcessingHours,
    ROUND(MIN(ca.DurationHours), 2) AS MinProcessingHours,
    ROUND(MAX(ca.DurationHours), 2) AS MaxProcessingHours
FROM FilteredApps fa
JOIN ClearedAssignments ca ON fa.ApplicationID = ca.ApplicationID
JOIN VerificationOffice vo ON fa.OfficeID = vo.OfficeID
GROUP BY vo.OfficeName, ca.StageName
ORDER BY vo.OfficeName, AvgProcessingHours DESC;



-- ----------------------------------------------------------------------------
-- BENCHMARK QUERY 2: OFFICER-WISE WORKLOAD, THROUGHPUT & FRAUD DETECTION
-- Goal: Analyze active officer performance, completed count, active backlog, and SLA.
-- ----------------------------------------------------------------------------

-- [2A] UNOPTIMIZED CANONICAL VERSION (Correlated Subqueries / Repeated Aggregations)
SELECT 
    off.BadgeNumber,
    off.OfficerName,
    off.OfficerRole,
    vof.OfficeName,
    (SELECT COUNT(*) 
     FROM VerificationAssignment va 
     WHERE va.OfficerID = off.OfficerID) AS TotalAssigned,
    (SELECT COUNT(*) 
     FROM VerificationAssignment va 
     WHERE va.OfficerID = off.OfficerID AND va.StageStatus = 'CLEARED') AS TotalCleared,
    (SELECT COUNT(*) 
     FROM VerificationAssignment va 
     WHERE va.OfficerID = off.OfficerID AND va.StageStatus = 'FLAGGED_ADVERSE') AS TotalFlaggedAdverse,
    (SELECT COUNT(*) 
     FROM VerificationAssignment va 
     WHERE va.OfficerID = off.OfficerID AND va.StageStatus IN ('ASSIGNED', 'IN_PROGRESS')) AS ActiveBacklog,
    (SELECT ROUND(AVG((julianday(va.CompletedTimestamp) - julianday(va.AssignedTimestamp)) * 24.0), 2)
     FROM VerificationAssignment va 
     WHERE va.OfficerID = off.OfficerID AND va.StageStatus = 'CLEARED' AND va.CompletedTimestamp IS NOT NULL) AS AvgTurnaroundHours
FROM VerificationOfficer off
JOIN VerificationOffice vof ON off.OfficeID = vof.OfficeID
WHERE off.AccountStatus = 'ACTIVE'
ORDER BY ActiveBacklog DESC, TotalCleared DESC;


-- [2B] HEURISTICALLY & COST-OPTIMIZED VERSION (Early Grouping / Pre-Aggregation Pushdown)
-- Replaces multiple correlated subqueries with a single indexed hash aggregate
WITH OfficerStageMetrics AS (
    SELECT 
        OfficerID,
        COUNT(*) AS TotalAssigned,
        COUNT(CASE WHEN StageStatus = 'CLEARED' THEN 1 END) AS TotalCleared,
        COUNT(CASE WHEN StageStatus = 'FLAGGED_ADVERSE' THEN 1 END) AS TotalFlaggedAdverse,
        COUNT(CASE WHEN StageStatus IN ('ASSIGNED', 'IN_PROGRESS') THEN 1 END) AS ActiveBacklog,
        ROUND(AVG(
            CASE 
                WHEN StageStatus = 'CLEARED' AND CompletedTimestamp IS NOT NULL 
                THEN ((julianday(CompletedTimestamp) - julianday(AssignedTimestamp)) * 24.0)
            END
        ), 2) AS AvgTurnaroundHours
    FROM VerificationAssignment
    GROUP BY OfficerID
)
SELECT 
    off.BadgeNumber,
    off.OfficerName,
    off.OfficerRole,
    vof.OfficeName,
    COALESCE(osm.TotalAssigned, 0) AS TotalAssigned,
    COALESCE(osm.TotalCleared, 0) AS TotalCleared,
    COALESCE(osm.TotalFlaggedAdverse, 0) AS TotalFlaggedAdverse,
    COALESCE(osm.ActiveBacklog, 0) AS ActiveBacklog,
    COALESCE(osm.AvgTurnaroundHours, 0.0) AS AvgTurnaroundHours,
    ROUND(
        CASE 
            WHEN COALESCE(osm.TotalAssigned, 0) > 0 
            THEN (COALESCE(osm.TotalCleared, 0) * 100.0 / osm.TotalAssigned) 
            ELSE 0.0 
        END, 1
    ) AS ClearanceRatePct
FROM VerificationOfficer off
JOIN VerificationOffice vof ON off.OfficeID = vof.OfficeID
LEFT JOIN OfficerStageMetrics osm ON off.OfficerID = osm.OfficerID
WHERE off.AccountStatus = 'ACTIVE'
ORDER BY ActiveBacklog DESC, TotalCleared DESC;



-- ----------------------------------------------------------------------------
-- BENCHMARK QUERY 3: STAGE-WISE WORKLOAD QUEUE WITH COMPOSITE B+ TREE SCAN
-- Evaluates the index seek performance on (CurrentStage, SubmissionTimestamp, Priority)
-- ----------------------------------------------------------------------------
EXPLAIN QUERY PLAN
SELECT ApplicationID, SubmissionTimestamp, Priority, ApplicantID
FROM Application
WHERE CurrentStage = 'POLICE_VERIFICATION'
  AND SubmissionTimestamp >= '2026-01-01 00:00:00'
ORDER BY SubmissionTimestamp ASC;

