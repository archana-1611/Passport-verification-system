# Passport / National ID Issuance and Verification System
### DBMS Subject Capstone Project • Single-City Edition: Chennai Metropolitan Region

---

## Executive Summary

The **Passport/National ID Issuance and Verification System** is a comprehensive, production-grade DBMS capstone project engineered for **Chennai City (Regional Passport Office, Rayala Towers, Anna Salai)**.

It models the entire lifecycle of citizen identity vetting, fraud detection, document proof validation, and passport booklet issuance across 4 rigorous academic DBMS modules:
1. **Module 1 - EER Modeling**: Strong entities (`Applicant`, `Application`, `VerificationOfficer`, `VerificationOffice`, `IssuanceRecord`), Weak entity `Document` with identifying parent relationship and cascade deletion, and Disjoint/Total specialization hierarchy (`BirthCertificateDoc`, `AddressProofDoc`, `IdentityProofDoc`).
2. **Module 2 - Full Normalization Pipeline (1NF through 4NF)**: Progressive mathematical normalization from UNF $\rightarrow$ 1NF $\rightarrow$ 2NF $\rightarrow$ 3NF (transitive office address dependency removal), BCNF (overlapping candidate keys in officer stage certification), and 4NF (eliminating Multi-Valued Dependency between previous residential history and family references).
3. **Module 3 - Indexing & Physical Storage**: Composite B+Tree indexing `(ApplicationID, CurrentStage, SubmissionDate)`, queue workload B+Tree index `(CurrentStage, SubmissionTimestamp, Priority)`, tree height & fan-out calculations for 20M records, and Content-Addressable Storage (CAS) with SHA-256 deduplication for high-volume document blobs.
4. **Module 4 - Query Optimization**: Multi-join queries for stage SLA processing time and officer-wise workload using relational algebra heuristic transformations (predicate pushdown, projection pruning, early aggregation) and cost-based covering index scans (`EXPLAIN QUERY PLAN`).

---

## How to Run the Web Application & Demo

### Option 1: Quick Launch (1 Click on Windows)
Simply double-click **`run_ui.bat`** in this folder, or run:
```powershell
.\run_ui.bat
```
This automatically verifies the database, launches the Flask server at `http://127.0.0.1:5000`, and opens your web browser!

### Option 2: Manual Start via Terminal
```powershell
# 1. (Optional) Run the database test harness & verification benchmarks
python demo_runner.py

# 2. Start the Interactive Web Portal
python app.py
```
Then open: **`http://127.0.0.1:5000`**

---

## Interactive Web UI Features

1. **City Operational Dashboard**:
   - Live KPI cards: Total applications, Passports issued, Active in-progress pipeline, Weak-entity documents.
   - **Stage SLA Duration Chart (Chart.js)**: Average processing hours across verification desks (Police check ~38 hrs, Document scrutiny ~3.3 hrs, Biometrics ~1.5 hrs, Final clearance ~2.7 hrs).
   - **Officer Performance Leaderboard**: Cleared vs Flagged adverse/fraudulent submissions across 8 certified officers at Chennai RPO.
2. **Applications Dossier & Workflow Tracker**:
   - Filter by stage (`DOCUMENT_VERIFICATION`, `POLICE_VERIFICATION`, `BIOMETRICS`, `FINAL_APPROVAL`, `ISSUED`, `REJECTED`) or search by name/application ID/locality.
   - Click any record to inspect the **Full Citizen Dossier**:
     - Demographics & Aadhaar identity.
     - **4NF Previous Residential History**: Independent records from `ApplicantPreviousAddress` across Chennai localities (Anna Nagar, T. Nagar, Adyar, Mylapore, Velachery, etc.).
     - **4NF Family References**: Independent vouching contacts from `ApplicantFamilyReference`.
     - **Weak-Entity Documents**: Greater Chennai Municipal Corp Birth Proof, TNEB Electricity Bill / Rental Deed, and Driving License / PAN with SHA-256 hashes.
     - **Multi-Stage Verification Audit Trail**: Officer badge numbers, remarks, duration, and digital signatures.
     - **Passport Credential Preview**: Rendered for issued applications with official **MRZ (Machine Readable Zone OCR-B)** code.
   - **Live "Advance Stage" Action**: Move applications interactively through stages and watch the final passport credential generate live!
3. **New Application Submission Form**:
   - Submit new citizen applications from the UI, which executes transactional inserts across all 4NF tables and weak-entity document subclasses.
4. **Query Optimizer & EXPLAIN Lab**:
   - Execute Benchmark Query 1 & 2 in **Unoptimized Canonical** vs **Heuristically & Cost-Optimized** modes.
   - Displays live execution latency in milliseconds ($\approx 2 - 6\text{ ms}$) and visual `EXPLAIN QUERY PLAN` tree steps (`COVERING INDEX SCAN` vs table scans).
5. **DBMS Theory & Viva Guide Tab**:
   - Dedicated interactive tab with diagrams, formal functional dependency proofs, and B+Tree mathematical calculators ready for your professor/evaluator presentation!

---

## Single-City (Chennai) Relational Schema Summary

$$\begin{aligned}
\text{VerificationOffice} & (\mathbf{OfficeID}, \text{OfficeCode}, \text{OfficeName}, \text{OfficeType}, \text{JurisdictionZone}, \text{OfficeAddress}, \text{ContactPhone}) \\
\text{Applicant} & (\mathbf{ApplicantID}, \text{NationalIdentityNo}, \text{FirstName}, \text{LastName}, \text{DOB}, \text{Gender}, \text{Email}, \text{Phone}, \text{Address}, \text{City}, \text{PostalCode}) \\
\text{ApplicantPreviousAddress} & (\mathbf{AddressHistoryID}, \text{ApplicantID}, \text{StreetAddress}, \text{City}, \text{PostalCode}, \text{ResidedFrom}, \text{ResidedTo}) \quad \text{[4NF]} \\
\text{ApplicantFamilyReference} & (\mathbf{ReferenceID}, \text{ApplicantID}, \text{FullName}, \text{Relationship}, \text{ContactPhone}, \text{Email}) \quad \text{[4NF]} \\
\text{VerificationOfficer} & (\mathbf{OfficerID}, \text{OfficeID}, \text{BadgeNumber}, \text{OfficerName}, \text{OfficerRole}, \text{ClearanceLevel}, \text{AccountStatus}) \\
\text{OfficerStageCertification} & (\mathbf{OfficerID}, \text{CertifiedStage}, \text{CertificationDate}) \quad \text{[BCNF]} \\
\text{Application} & (\mathbf{ApplicationID}, \text{ApplicantID}, \text{OfficeID}, \text{AppType}, \text{SubmissionTimestamp}, \text{CurrentStage}, \text{OverallStatus}, \text{Priority}) \\
\text{Document} & (\mathbf{DocumentID}, \text{ApplicationID}, \text{DocCategory}, \text{StorageURI}, \text{FileHashSHA256}, \text{FileSize}, \text{MimeType}, \text{Status}) \quad \text{[Weak Entity]} \\
\text{BirthCertificateDoc} & (\mathbf{DocumentID}, \text{CertificateNumber}, \text{IssuingAuthority}, \text{PlaceOfBirth}, \text{RegistrationDate}) \\
\text{AddressProofDoc} & (\mathbf{DocumentID}, \text{ProofCategory}, \text{AddressLine1}, \text{City}, \text{PostalCode}, \text{ValidityPeriodMonths}) \\
\text{IdentityProofDoc} & (\mathbf{DocumentID}, \text{IDType}, \text{DocumentNumber}, \text{IssuingCountry}, \text{ExpiryDate}) \\
\text{VerificationAssignment} & (\mathbf{AssignmentID}, \text{ApplicationID}, \text{OfficerID}, \text{StageName}, \text{AssignedTime}, \text{CompletedTime}, \text{StageStatus}, \text{Remarks}) \\
\text{IssuanceRecord} & (\mathbf{IssuanceID}, \text{ApplicationID}, \text{PassportNumber}, \text{BookletType}, \text{IssueDate}, \text{ExpiryDate}, \text{MRZCode}, \text{TrackingNo})
\end{aligned}$$

---

## File Directory Map

- 🌐 [app.py](file:///c:/Users/senth/OneDrive/Documents/PASSPORT%20VEROFICATION/app.py) — Flask web server with REST APIs.
- 🎨 [templates/index.html](file:///c:/Users/senth/OneDrive/Documents/PASSPORT%20VEROFICATION/templates/index.html) — Interactive Web UI (Tailwind CSS + Chart.js).
- ⚙️ [demo_runner.py](file:///c:/Users/senth/OneDrive/Documents/PASSPORT%20VEROFICATION/demo_runner.py) — Automated test harness and benchmark engine.
- 🚀 [run_ui.bat](file:///c:/Users/senth/OneDrive/Documents/PASSPORT%20VEROFICATION/run_ui.bat) — One-click launcher for Windows.
- 🗄️ [passport_system.db](file:///c:/Users/senth/OneDrive/Documents/PASSPORT%20VEROFICATION/passport_system.db) — Single-city SQLite database.
- 📄 [01_EER_MODELING.md](file:///c:/Users/senth/OneDrive/Documents/PASSPORT%20VEROFICATION/docs/01_EER_MODELING.md) — Module 1 EER documentation.
- 📄 [02_NORMALIZATION_PIPELINE.md](file:///c:/Users/senth/OneDrive/Documents/PASSPORT%20VEROFICATION/docs/02_NORMALIZATION_PIPELINE.md) — Module 2 Normalization proofs.
- 📄 [03_INDEXING_AND_STORAGE_DESIGN.md](file:///c:/Users/senth/OneDrive/Documents/PASSPORT%20VEROFICATION/docs/03_INDEXING_AND_STORAGE_DESIGN.md) — Module 3 B+Tree calculations.
- 📄 [04_QUERY_OPTIMIZATION_ANALYSIS.md](file:///c:/Users/senth/OneDrive/Documents/PASSPORT%20VEROFICATION/docs/04_QUERY_OPTIMIZATION_ANALYSIS.md) — Module 4 Query trees & cost models.
- 💾 [sql/01_schema_ddl.sql](file:///c:/Users/senth/OneDrive/Documents/PASSPORT%20VEROFICATION/sql/01_schema_ddl.sql) — DDL scripts.
- 💾 [sql/02_sample_data.sql](file:///c:/Users/senth/OneDrive/Documents/PASSPORT%20VEROFICATION/sql/02_sample_data.sql) — Seed data script.
- 💾 [sql/03_optimized_queries.sql](file:///c:/Users/senth/OneDrive/Documents/PASSPORT%20VEROFICATION/sql/03_optimized_queries.sql) — Optimized SQL queries.
