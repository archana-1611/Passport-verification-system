# Module 3: Indexing and Physical Storage Organization
## Passport and National ID Issuance & Verification System

---

### 1. Composite B+ Tree Indexing Strategy

In a national passport processing system handling tens of millions of records, query throughput and response latencies depend on well-structured B+ Tree indexes.

#### 1.1 Composite B+ Tree Structure: `(ApplicationID, CurrentStage, SubmissionDate)`

A composite B+ Tree maintains keys in strict **lexicographical sorted order**:
$$(K_1, K_2, K_3) \equiv (\text{ApplicationID}, \text{CurrentStage}, \text{SubmissionDate})$$

```
                            ┌──────────────────────────────────────────────┐
                            │               Root B+Tree Node               │
                            │  [ APP-0050000 | APP-0100000 | APP-0150000 ] │
                            └──────────────────────┬───────────────────────┘
                                                   │
                  ┌────────────────────────────────┴───────────────────────────────┐
                  ▼                                                                ▼
      ┌───────────────────────┐                                        ┌───────────────────────┐
      │  Intermediate Node 1  │                                        │  Intermediate Node 2  │
      │ [ APP-0010000 | ... ] │                                        │ [ APP-0120000 | ... ] │
      └───────────┬───────────┘                                        └───────────┬───────────┘
                  │                                                                │
     ┌────────────┴────────────┐                                      ┌────────────┴────────────┐
     ▼                         ▼                                      ▼                         ▼
┌─────────┐               ┌─────────┐                            ┌─────────┐               ┌─────────┐
│Leaf P1  │ ◄───────────► │Leaf P2  │ ◄────────────────────────► │Leaf P3  │ ◄───────────► │Leaf P4  │
└─────────┘               └─────────┘                            └─────────┘               └─────────┘
 [APP-0001, POLICE, 2026-01-10] -> RID
 [APP-0001, BIOMET, 2026-01-12] -> RID
 [APP-0002, SUBMIT, 2026-01-11] -> RID
```

#### 1.2 Mathematical Fan-out and Tree Height Analysis

Let:
- Page size (Disk Block Size) $B = 8192 \text{ bytes}$ (8 KB standard page).
- Page header overhead $H = 64 \text{ bytes}$.
- Pointer size $P = 8 \text{ bytes}$ (64-bit block address).
- Key Components:
  - `ApplicationID`: UUID / VARCHAR(20) $\approx 20 \text{ bytes}$.
  - `CurrentStage`: VARCHAR(25) $\approx 25 \text{ bytes}$.
  - `SubmissionDate`: TIMESTAMP $\approx 8 \text{ bytes}$.
  - Key Tuple Size $K_{\text{size}} = 20 + 25 + 8 = 53 \text{ bytes}$.
- Total entry size in internal node = $K_{\text{size}} + P = 53 + 8 = 61 \text{ bytes}$.

##### Fan-out Calculation ($b$):
$$b = \left\lfloor \frac{B - H}{K_{\text{size}} + P} \right\rfloor = \left\lfloor \frac{8192 - 64}{61} \right\rfloor = \left\lfloor \frac{8128}{61} \right\rfloor = 133 \text{ pointers per internal node}.$$

Assuming an average node fill factor of $70\%$ (standard B+ Tree post-insertion split equilibrium):
$$b_{\text{eff}} \approx 133 \times 0.70 \approx 93.$$

##### Tree Height for $N = 20,000,000$ (Twenty Million Historical Applications):
$$\text{Height } h = \left\lceil \log_{b_{\text{eff}}} \left( \frac{N}{\text{LeafCapacity}} \right) \right\rceil + 1$$

If each leaf node holds $\approx 90$ index entries (with Row Identifiers):
$$\text{Leaf Pages} = \frac{20,000,000}{90} \approx 222,222 \text{ pages}.$$
$$h = \left\lceil \log_{93}(222,222) \right\rceil + 1 = \lceil 2.72 \rceil + 1 = 3 + 1 = 4 \text{ levels}.$$

**I/O Guarantee**: Any point lookup requires at most **4 page reads** (and with Root + Level 1 cached in the DBMS Buffer Pool RAM, physical disk I/O drops to **1 or 2 reads** $\approx 0.1 \text{ ms}$).

---

### 2. The Leftmost Prefix Rule and Workload Optimization

#### 2.1 The Column Ordering Dilemma
Consider two high-frequency queries in our system:

- **Query Type A (Individual Tracking)**:
  ```sql
  SELECT * FROM Application 
  WHERE ApplicationID = 'APP-2026-9481' AND CurrentStage = 'POLICE_VERIFICATION';
  ```
- **Query Type B (Stage Backlog / Officer Workload Queue)**:
  ```sql
  SELECT ApplicationID, SubmissionDate, Priority 
  FROM Application 
  WHERE CurrentStage = 'POLICE_VERIFICATION' 
    AND SubmissionDate >= '2026-01-01'
  ORDER BY SubmissionDate ASC;
  ```

#### 2.2 Why `(ApplicationID, CurrentStage, SubmissionDate)` is Sub-optimal for Query B:
Under composite index `(ApplicationID, CurrentStage, SubmissionDate)`:
- Keys are sorted primarily by `ApplicationID`.
- Applications with `CurrentStage = 'POLICE_VERIFICATION'` are scattered across every leaf node of the B+ tree.
- The DBMS **cannot perform an Index Range Scan** for Query B using this index because `CurrentStage` is in position 2 without an equality condition on position 1 (`ApplicationID`).
- The engine would be forced into an expensive **Full Index Scan** or **Seq Scan** of millions of tuples.

#### 2.3 The Dual-Index Solution (Clustered + Covering Workload Index)

To achieve optimal performance across both workloads, we deploy:

1. **Clustered / Primary Key Index**:
   ```sql
   CREATE UNIQUE INDEX idx_app_pk_composite 
   ON Application (ApplicationID, CurrentStage, SubmissionDate);
   ```
   *Optimizes point lookup, status updates, and lifecycle audit history.*

2. **Covering Stage-Workload Index**:
   ```sql
   CREATE INDEX idx_stage_workload_covering 
   ON Application (CurrentStage, SubmissionDate, ApplicationID, Priority)
   INCLUDE (ApplicantID, OfficeID);
   ```
   *Mechanics*:
   - `CurrentStage` is leading: perfectly aligns with stage queue filters.
   - `SubmissionDate` is secondary: serves `ORDER BY SubmissionDate` directly from the index leaf nodes (**Zero-Cost Sort / Top-N Heap Avoidance**).
   - `INCLUDE` columns provide an **Index-Only Scan** without touching the table heap!

---

### 3. File Organization for High-Volume Document Storage

#### 3.1 Domain Storage Characteristics
- **Volume**: 5,000,000 applications/year $\times$ 3 documents/application = 15,000,000 documents/year.
- **Payload Size**: High-resolution PDFs/scans average 800 KB to 2.5 MB per document.
- **Annual Data Footprint**: $15,000,000 \times 1.5 \text{ MB} \approx 22.5 \text{ Terabytes/year}$.

#### 3.2 Evaluation of File Organization Architectures

| Architecture | Mechanism | Buffer Pool Impact | Backup / WAL Impact | Latency / Scalability | Verdict |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. In-Line BLOB Heap Storage** | Raw binary stored directly in table data pages | **Catastrophic**: 8KB pages fragmented; cache thrashing flushes relational index pages | Extreme: WAL logs every megabyte; DB backups balloon to 50+ TB | Sequential table scans time out; concurrent update deadlocks | **REJECTED** |
| **2. DBMS TOAST Storage** | Out-of-line chunking with automatic LZ compression | Moderate: Blobs stored in separate auxiliary heap; main table pages stay lean | High: All binary churn passes through database transaction logs | Good for small documents (<100KB); degrades under multi-terabyte scale | **SUITABLE ONLY FOR THUMBNAILS** |
| **3. Partitioned Relational Metadata + Clustered Storage** | Partition table by `UploadDate` / `DocCategory`; metadata rows lean (approx 120 bytes) | High efficiency: 100,000 metadata rows fit into 12 MB RAM | Minimal: DB engine handles structured state only | Extremely fast indexing; zero bloat on relational buffer pool | **RECOMMENDED FOR METADATA** |
| **4. Hybrid Relational Metadata + Content-Addressable Object Store (CAS)** | Database stores immutable metadata + SHA-256 hash + S3/Ceph URI; BLOBs reside in distributed S3 storage | **Optimal**: Database never touches raw bytes; cache hits for metadata $\approx 99.8\%$ | Minimal: Database WAL and backups are tiny (< 5 GB); S3 handles multi-AZ durability | Unlimited horizontal scalability; CDN acceleration; pre-signed URL auth | **CHOSEN ARCHITECTURE** |

---

### 4. Detailed Specification of the Hybrid Storage Engine

```
 ┌────────────────────────────────────────────────────────────────────────┐
 │                      APPLICATION TIER (REST API)                       │
 └───────────────────┬────────────────────────────────┬───────────────────┘
                     │ 1. Metadata Write              │ 2. Direct Streaming
                     ▼                                ▼
 ┌──────────────────────────────────────┐  ┌──────────────────────────────┐
 │         POSTGRESQL / RDBMS           │  │    S3 / DISTRIBUTED VAULT    │
 │ ──────────────────────────────────── │  │ ──────────────────────────── │
 │  Document Metadata Table             │  │  Bucket: /passport-vault/    │
 │  - DocumentID (UUID)                 │  │  Structure:                  │
 │  - ApplicationID (FK)                │  │  /{Year}/{Month}/{DocType}/  │
 │  - SHA256_Checksum (Deduplication)   │  │  /{FileHash}.pdf             │
 │  - StorageURI                        │  │                              │
 │  - ByteSize, MimeType                │  │  Features:                   │
 │  - UploadTimestamp                   │  │  - WORM (Write-Once-Read)    │
 │  - VerificationStatus                │  │  - AES-256 Server Encryption │
 └──────────────────────────────────────┘  │  - Lifecycle Auto-Glacier    │
                                           └──────────────────────────────┘
```

#### 4.1 Content-Addressable Deduplication (CAS)
- When a citizen or agent re-submits a birth certificate or electricity bill, the application server computes the cryptographic hash:
  $$\text{FileHash} = \text{SHA-256}(\text{BinaryPayload})$$
- Before streaming the payload to the storage vault, the database checks:
  ```sql
  SELECT StorageURI FROM Document WHERE FileHashSHA256 = :FileHash LIMIT 1;
  ```
- If a match is found (e.g. spouse submitting the same utility bill as address proof), the existing `StorageURI` is reused, saving physical disk space while isolating permissions per `ApplicationID`.

#### 4.2 Table Partitioning Strategy
The high-volume `Document` metadata table is partitioned by Range using `UploadTimestamp` (Monthly/Yearly):

```sql
CREATE TABLE Document (
    DocumentID UUID NOT NULL,
    ApplicationID UUID NOT NULL,
    DocCategory VARCHAR(30) NOT NULL,
    StorageURI VARCHAR(512) NOT NULL,
    FileHashSHA256 CHAR(64) NOT NULL,
    FileSize INT NOT NULL,
    MimeType VARCHAR(50) NOT NULL,
    UploadTimestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    VerificationStatus VARCHAR(20) NOT NULL DEFAULT 'PENDING',
    CONSTRAINT pk_document PRIMARY KEY (DocumentID, UploadTimestamp)
) PARTITION BY RANGE (UploadTimestamp);

-- Partition for Year 2026
CREATE TABLE Document_2026_Q1 PARTITION OF Document
    FOR VALUES FROM ('2026-01-01 00:00:00') TO ('2026-04-01 00:00:00');

CREATE TABLE Document_2026_Q2 PARTITION OF Document
    FOR VALUES FROM ('2026-04-01 00:00:00') TO ('2026-07-01 00:00:00');
```

**Benefits**:
1. **Partition Pruning**: Queries filtering by upload window inspect only relevant partition slices, ignoring older multi-million row partitions.
2. **Maintenance and Archival**: Historical quarters (e.g. 5-year-old records) can be detached and archived instantaneously using `ALTER TABLE ... DETACH PARTITION` without locking the active database table.

