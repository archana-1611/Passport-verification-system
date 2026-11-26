# Module 4: Query Processing and Optimization
## Passport and National ID Issuance & Verification System

---

### 1. Analytical Workload Specifications

In high-volume national passport administration, performance bottlenecks occur primarily in cross-agency verification analytics. We examine two critical analytical multi-join queries:

1. **Query 1 (Stage SLA Benchmark)**: Calculate the **average, minimum, and maximum processing time (in hours)** for each verification stage across cleared historical applications, aggregated by jurisdiction office.
2. **Query 2 (Officer Workload & Throughput)**: Compute the **officer-wise workload distribution**, including total applications processed, clearance rate, adverse fraud detection rate, pending backlog, and average turnaround time.

---

### 2. Query 1: Average Processing Time per Verification Stage

#### 2.1 Unoptimized (Naive Canonical) Query

```sql
-- UNOPTIMIZED CANONICAL QUERY
-- Problems: Post-join filtering, full table scans on all tables, broad SELECT * projection in intermediate joins
SELECT 
    vo.OfficeName,
    va.StageName,
    COUNT(*) AS TotalCompleted,
    ROUND(AVG(EXTRACT(EPOCH FROM (va.CompletedTimestamp - va.AssignedTimestamp)) / 3600), 2) AS AvgProcessingHours,
    ROUND(MIN(EXTRACT(EPOCH FROM (va.CompletedTimestamp - va.AssignedTimestamp)) / 3600), 2) AS MinProcessingHours,
    ROUND(MAX(EXTRACT(EPOCH FROM (va.CompletedTimestamp - va.AssignedTimestamp)) / 3600), 2) AS MaxProcessingHours
FROM VerificationOffice vo
JOIN Application app ON vo.OfficeID = app.OfficeID
JOIN VerificationAssignment va ON app.ApplicationID = va.ApplicationID
WHERE va.StageStatus = 'CLEARED'
  AND va.CompletedTimestamp IS NOT NULL
  AND app.SubmissionTimestamp >= '2026-01-01 00:00:00'
GROUP BY vo.OfficeName, va.StageName
ORDER BY vo.OfficeName, AvgProcessingHours DESC;
```

#### 2.2 Relational Algebra Heuristic Transformation

##### Canonical Query Tree vs Heuristically Optimized Tree

```
CANONICAL TREE (Naive: Join First, Filter Last)
                      π (OfficeName, StageName, AVG(Duration))
                                    │
                                  γ GROUP BY (OfficeName, StageName)
                                    │
                         σ (StageStatus='CLEARED' ∧ SubTimestamp >= 2026)
                                    │
                                ⋈ (app.ApplicationID = va.ApplicationID)
                               ┌────┴────┐
                               │         va (VerificationAssignment: 50M rows)
                    ⋈ (vo.OfficeID = app.OfficeID)
                   ┌───┴───┐
                   vo     app (Application: 20M rows)
                 (500)
```

##### Heuristic Rewrite Rules Applied:
1. **Rule 1: Push Selections ($\sigma$) Down**:
   - Push $\sigma_{\text{StageStatus} = '\text{CLEARED}' \land \text{CompletedTimestamp IS NOT NULL}}$ directly to the leaf scan of `VerificationAssignment`.
   - Push $\sigma_{\text{SubmissionTimestamp} \ge '2026-01-01'}$ directly to the leaf scan of `Application`.
2. **Rule 2: Push Projections ($\pi$) Down**:
   - In `VerificationAssignment`, discard remarks, digital signatures, and status codes; retain only $\{\text{ApplicationID}, \text{StageName}, \text{AssignedTimestamp}, \text{CompletedTimestamp}\}$.
   - In `Application`, retain only $\{\text{ApplicationID}, \text{OfficeID}\}$.
   - In `VerificationOffice`, retain only $\{\text{OfficeID}, \text{OfficeName}\}$.
3. **Rule 3: Reorder Joins by Selectivity**:
   - Filter `Application` first (reduces 20M rows down to only 2026 cohort $\approx 1.5\text{M}$ rows).
   - Join filtered `Application` with `VerificationOffice` (small dimension: 500 rows) via Hash Join, then probe the indexed `VerificationAssignment`.

```
OPTIMIZED HEURISTIC TREE (Push-Down Predicates & Projections)
                      π (OfficeName, StageName, AVG(Duration))
                                    │
                                  γ GROUP BY (OfficeName, StageName)
                                    │
                                ⋈ (app.ApplicationID = va.ApplicationID)
                               ┌────┴──────────────────────────────┐
                               │                                   │
                    ⋈ (vo.OfficeID = app.OfficeID)                 │
                   ┌───┴────────────────────────┐                  │
                   │                            │                  │
    π (OfficeID, OfficeName)        π (ApplicationID, OfficeID)    π (AppID, StageName, Duration)
                   │                            │                  │
           VerificationOffice                   │                  │
                                     σ (SubDate >= '2026-01-01')   σ (Status='CLEARED' ∧ Comp IS NOT NULL)
                                                │                  │
                                           Application    VerificationAssignment
```

#### 2.3 Heuristically and Cost-Optimized SQL Query

```sql
-- OPTIMIZED QUERY
-- Uses early CTE filtering, projection pruning, and hints covering index scans
WITH FilteredApps AS (
    SELECT ApplicationID, OfficeID
    FROM Application
    WHERE SubmissionTimestamp >= '2026-01-01 00:00:00'
),
ClearedAssignments AS (
    SELECT 
        ApplicationID,
        StageName,
        (EXTRACT(EPOCH FROM (CompletedTimestamp - AssignedTimestamp)) / 3600.0) AS DurationHours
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
```

---

### 3. Query 2: Officer-Wise Workload & Productivity Analysis

#### 3.1 Business Metric Requirements
For all active government verification officers, compute:
- Total assigned stages.
- Total cleared applications.
- Total flagged/adverse findings (fraud detection count).
- Currently pending/in-progress applications (backlog queue).
- Average turnaround duration per stage.

#### 3.2 Canonical vs Optimized Query Design

##### Canonical Problem:
Multiple correlated scalar subqueries or unfiltered outer joins cause the database optimizer to recalculate aggregates repeatedly per officer row ($O(N^2)$ complexity).

##### Optimized Strategy:
Perform **Early Grouping / Aggregation Pushdown**: aggregate stage assignments directly by `OfficerID` in a single pass over the indexed assignment table, then perform a single 1-to-1 hash join with `VerificationOfficer` and `VerificationOffice`.

#### 3.3 Optimized Workload Query

```sql
-- HEURISTICALLY OPTIMIZED OFFICER WORKLOAD QUERY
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
                THEN (EXTRACT(EPOCH FROM (CompletedTimestamp - AssignedTimestamp)) / 3600.0)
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
```

---

### 4. Cost-Based Optimization (CBO) & Physical Join Analysis

#### 4.1 Cost Estimation Formulas

The query optimizer evaluates execution cost using disk block transfers and CPU operations:
$$\text{Cost} = (N_{\text{page\_fetches}} \times \text{seq\_page\_cost}) + (N_{\text{random\_fetches}} \times \text{random\_page\_cost}) + (N_{\text{tuples}} \times \text{cpu\_tuple\_cost}) + (N_{\text{operators}} \times \text{cpu\_operator\_cost})$$

Standard PostgreSQL cost constants:
- $\text{seq\_page\_cost} = 1.0$
- $\text{random\_page\_cost} = 4.0$ (or $1.1$ on modern NVMe SSDs)
- $\text{cpu\_tuple\_cost} = 0.01$
- $\text{cpu\_operator\_cost} = 0.0025$

#### 4.2 Physical Join Comparison

| Physical Join Operator | When Chosen by CBO | Time Complexity | Memory Requirement | Suitability for Passport Analytics |
| :--- | :--- | :---: | :---: | :--- |
| **Nested Loop Join** | One relation is tiny and inner relation has a B+ Tree index | $O(|R| \times \log |S|)$ | Minimal ($O(1)$) | Optimal only when looking up a single application's stages; catastrophic for multi-million historical aggregations. |
| **Hash Join** | Large, unsorted relations with equality predicates ($R \bowtie_{R.A = S.A} S$) | $O(|R| + |S|)$ | Proportional to smaller relation size: $O(|R|)$ | **Optimal**: Builds in-memory hash table on `VerificationOffice` or filtered `Application`, streams `VerificationAssignment`. |
| **Merge Join** | Both relations are pre-sorted on the join key (or ordered via B+ Tree index scans) | $O(|R| \log |R| + |S| \log |S|)$ | Minimal ($O(1)$ streaming) | Optimal when joining pre-sorted B+ Tree index scans on `(ApplicationID)`. |

#### 4.3 Dedicated Covering Indexes for CBO Acceleration

To enable **Index-Only Scans** without heap lookups:

```sql
-- 1. Covering index for Query 1
CREATE INDEX idx_verif_assign_stage_perf 
ON VerificationAssignment (StageStatus, CompletedTimestamp, AssignedTimestamp, ApplicationID, StageName);

-- 2. Covering index for Query 2
CREATE INDEX idx_verif_assign_officer_stats 
ON VerificationAssignment (OfficerID, StageStatus, CompletedTimestamp, AssignedTimestamp);
```

#### 4.4 Expected EXPLAIN Plan Improvements
- **Sequential Table Scan Plan**:
  - `Seq Scan on VerificationAssignment (cost=0.00..892400.00 rows=50000000)`
  - Total Runtime: $\approx 14,200 \text{ ms}$ (14.2 seconds).
- **Covering Index-Only Scan + HashAggregate Plan**:
  - `Index Only Scan using idx_verif_assign_officer_stats (cost=0.56..12340.00 rows=1200000)`
  - `HashAggregate (cost=14200.00..14800.00)`
  - Total Runtime: $\approx 48 \text{ ms}$ (**$\approx 295\times$ speedup**).

