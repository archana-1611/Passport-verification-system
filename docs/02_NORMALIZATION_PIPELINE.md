# Module 2: Full Normalization Pipeline (UNF to 4NF)
## Passport and National ID Issuance & Verification System

---

### 1. The Denormalized Application Form (Unnormalized Form - UNF)

In legacy government workflows, intake portals often store application records as a flattened, monolithic table (or multi-table spreadsheet dump). This denormalized representation contains repeating groups, multi-valued attributes, transitive dependencies, and overlapping candidate key conflicts.

#### 1.1 Universal Relation Schema ($R_{\text{UNF}}$)

$$\begin{aligned}
R_{\text{UNF}} = \{ & \text{AppID}, \text{AppDate}, \text{AppType}, \text{AppStatus}, \\
& \text{CitID}, \text{CitName}, \text{CitDOB}, \text{CitGender}, \text{CitPhone}, \text{CitEmail}, \\
& \text{OfficeID}, \text{OfficeName}, \text{OfficeCode}, \text{OfficeAddress}, \text{OfficeZone}, \\
& \text{OfficerID}, \text{OfficerName}, \text{OfficerBadge}, \text{OfficerStageRole}, \\
& \text{StageName}, \text{StageAssignTime}, \text{StageEndTime}, \text{StageStatus}, \text{StageRemarks}, \\
& \text{Doc1\_Type}, \text{Doc1\_Num}, \text{Doc1\_Issuer}, \text{Doc1\_StorageURI}, \text{Doc1\_Hash}, \\
& \text{Doc2\_Type}, \text{Doc2\_Num}, \text{Doc2\_Issuer}, \text{Doc2\_StorageURI}, \text{Doc2\_Hash}, \\
& \text{Doc3\_Type}, \text{Doc3\_Num}, \text{Doc3\_Issuer}, \text{Doc3\_StorageURI}, \text{Doc3\_Hash}, \\
& \text{PreviousAddresses\_List}, \text{FamilyReferences\_List}, \\
& \text{PassportNo}, \text{IssueDate}, \text{ExpiryDate}, \text{MRZCode}, \text{TrackingNo} \}
\end{aligned}$$

#### 1.2 Anomalies in $R_{\text{UNF}}$
1. **Insertion Anomaly**:
   - Cannot register a new Verification Officer until they are assigned to an application.
   - Cannot create a Verification Office without an active application assigned to it.
   - Cannot record a citizen without creating an active passport application.
2. **Deletion Anomaly**:
   - If an application is rejected and expunged, the historical data of the verification officer or office is inadvertently deleted.
   - Deleting an unverified application deletes the citizen's reference contacts.
3. **Update Anomaly**:
   - If a Passport Office changes its address or jurisdiction zone, every application record assigned to that office must be updated. Any missed row results in data inconsistency.
4. **Structural Rigidity**:
   - The repeating document attributes (`Doc1_*`, `Doc2_*`, `Doc3_*`) limit applicants to exactly three documents. If an applicant requires four proofs (e.g., Tatkaal urgent verification requiring an extra affidavit), schema changes are mandated.

---

### 2. First Normal Form (1NF)

#### 2.1 Formal Condition
A relation $R$ is in **First Normal Form (1NF)** if and only if all underlying domains contain only **atomic (indivisible) values**, and there are no repeating groups or composite/multi-valued attributes.

#### 2.2 Violations Identified in $R_{\text{UNF}}$
1. **Repeating Groups**:
   - Columns `Doc1_*`, `Doc2_*`, `Doc3_*` violate attribute atomicity through columnar repetition.
2. **Multi-Valued String Lists**:
   - `PreviousAddresses_List`: Contains concatenated previous residences (e.g., `"12 Park Ave, NY (2021-2023); 44 Bay St, Boston (2023-2025)"`).
   - `FamilyReferences_List`: Contains concatenated reference contacts (e.g., `"John Doe (Brother, 555-1234); Jane Smith (Mother, 555-5678)"`).

#### 2.3 1NF Transformation
- Flatten repeating document columns into atomic document records.
- Deconstruct multi-valued address and contact lists into individual atomic rows.

$$\begin{aligned}
R_{\text{1NF}} = \{ & \mathbf{AppID}, \mathbf{DocType}, \mathbf{StageName}, \mathbf{PrevAddressID}, \mathbf{FamilyRefID}, \\
& \text{AppDate}, \text{AppType}, \text{AppStatus}, \text{CitID}, \text{CitName}, \text{CitDOB}, \text{CitGender}, \text{CitPhone}, \text{CitEmail}, \\
& \text{OfficeID}, \text{OfficeName}, \text{OfficeCode}, \text{OfficeAddress}, \text{OfficeZone}, \\
& \text{OfficerID}, \text{OfficerName}, \text{OfficerBadge}, \text{OfficerStageRole}, \\
& \text{StageAssignTime}, \text{StageEndTime}, \text{StageStatus}, \text{StageRemarks}, \\
& \text{DocNum}, \text{DocIssuer}, \text{DocStorageURI}, \text{DocHash}, \\
& \text{PrevStreetAddress}, \text{PrevCity}, \text{PrevPostalCode}, \text{ResidedFrom}, \text{ResidedTo}, \\
& \text{RefFullName}, \text{RefRelation}, \text{RefPhone}, \text{RefEmail}, \\
& \text{PassportNo}, \text{IssueDate}, \text{ExpiryDate}, \text{MRZCode}, \text{TrackingNo} \}
\end{aligned}$$

**Candidate Key for $R_{\text{1NF}}$**:
$$\text{Composite Candidate Key} = \{\mathbf{AppID}, \mathbf{DocType}, \mathbf{StageName}, \mathbf{PrevAddressID}, \mathbf{FamilyRefID}\}$$

---

### 3. Second Normal Form (2NF)

#### 3.1 Formal Condition
A relation $R$ is in **Second Normal Form (2NF)** if and only if:
1. $R$ is in 1NF.
2. Every non-prime attribute is **fully functionally dependent** on every candidate key (no non-prime attribute is partially dependent on any proper subset of a composite candidate key).

$$\forall X \rightarrow Y \in F, \quad \text{if } X \subset \text{Candidate Key}, \text{ then } Y \text{ must be prime (otherwise partial dependency exists)}.$$

#### 3.2 Identification of Partial Dependencies in $R_{\text{1NF}}$

Given the composite key $K = \{\mathbf{AppID}, \mathbf{DocType}, \mathbf{StageName}, \mathbf{PrevAddressID}, \mathbf{FamilyRefID}\}$:

1. **Partial Dependency on $\text{AppID}$ alone**:
   $$\text{AppID} \rightarrow \text{AppDate}, \text{AppType}, \text{AppStatus}, \text{CitID}, \text{CitName}, \text{CitDOB}, \text{OfficeID}, \text{OfficeName}, \text{OfficeAddress}, \text{PassportNo}, \text{IssueDate}, \dots$$
   *(These attributes do not depend on `DocType`, `StageName`, or background address history).*

2. **Partial Dependency of Document Details on $\{\text{AppID}, \text{DocType}\}$**:
   $$\{\text{AppID}, \text{DocType}\} \rightarrow \text{DocNum}, \text{DocIssuer}, \text{DocStorageURI}, \text{DocHash}$$
   *(Document details depend only on the application and document type, not on verification stages or family references).*

3. **Partial Dependency of Stage Details on $\{\text{AppID}, \text{StageName}\}$**:
   $$\{\text{AppID}, \text{StageName}\} \rightarrow \text{OfficerID}, \text{OfficerName}, \text{OfficerBadge}, \text{StageAssignTime}, \text{StageEndTime}, \text{StageStatus}$$

4. **Partial Dependency of Background History**:
   $$\text{PrevAddressID} \rightarrow \text{PrevStreetAddress}, \text{PrevCity}, \text{PrevPostalCode}, \text{ResidedFrom}, \text{ResidedTo}$$
   $$\text{FamilyRefID} \rightarrow \text{RefFullName}, \text{RefRelation}, \text{RefPhone}, \text{RefEmail}$$

#### 3.3 2NF Decomposition

To eliminate partial dependencies, we project $R_{\text{1NF}}$ into relations whose non-prime attributes depend on the full primary key of each respective relation:

1. **$R_{\text{Application\_2NF}}$**:
   $$\{\mathbf{AppID}, \text{AppDate}, \text{AppType}, \text{AppStatus}, \text{CitID}, \text{CitName}, \text{CitDOB}, \text{CitGender}, \text{CitPhone}, \text{CitEmail}, \text{OfficeID}, \text{OfficeName}, \text{OfficeCode}, \text{OfficeAddress}, \text{OfficeZone}, \text{PassportNo}, \text{IssueDate}, \text{ExpiryDate}, \text{MRZCode}, \text{TrackingNo}\}$$
   *Primary Key*: $\mathbf{AppID}$

2. **$R_{\text{Document\_2NF}}$**:
   $$\{\mathbf{AppID}, \mathbf{DocType}, \text{DocNum}, \text{DocIssuer}, \text{DocStorageURI}, \text{DocHash}\}$$
   *Primary Key*: $\{\mathbf{AppID}, \mathbf{DocType}\}$

3. **$R_{\text{StageVerification\_2NF}}$**:
   $$\{\mathbf{AppID}, \mathbf{StageName}, \text{OfficerID}, \text{OfficerName}, \text{OfficerBadge}, \text{OfficerStageRole}, \text{StageAssignTime}, \text{StageEndTime}, \text{StageStatus}, \text{StageRemarks}\}$$
   *Primary Key*: $\{\mathbf{AppID}, \mathbf{StageName}\}$

4. **$R_{\text{Background\_2NF}}$**:
   $$\{\mathbf{CitID}, \mathbf{PrevAddressID}, \mathbf{FamilyRefID}, \text{PrevStreetAddress}, \text{PrevCity}, \text{PrevPostalCode}, \text{ResidedFrom}, \text{ResidedTo}, \text{RefFullName}, \text{RefRelation}, \text{RefPhone}, \text{RefEmail}\}$$

---

### 4. Third Normal Form (3NF)

#### 4.1 Formal Condition
A relation $R$ is in **Third Normal Form (3NF)** if and only if:
1. $R$ is in 2NF.
2. For every non-trivial functional dependency $X \rightarrow Y$:
   - $X$ is a **superkey** of $R$, **OR**
   - Each attribute in $Y$ is a **prime attribute** (a member of some candidate key).
   *(Equivalently: No non-prime attribute is transitively dependent on any candidate key).*

#### 4.2 Identification of Transitive Dependencies in 2NF Relations

1. **In $R_{\text{Application\_2NF}}$** (Primary Key = $\text{AppID}$):
   - $\text{AppID} \rightarrow \text{OfficeID}$
   - $\text{OfficeID} \rightarrow \text{OfficeName}, \text{OfficeCode}, \text{OfficeAddress}, \text{OfficeZone}$
   - Therefore, $\text{AppID} \rightarrow \text{OfficeAddress}$ is a **transitive dependency** through non-superkey $\text{OfficeID}$.
   - Similarly: $\text{AppID} \rightarrow \text{CitID}$ and $\text{CitID} \rightarrow \text{CitName}, \text{CitDOB}, \text{CitGender}, \text{CitPhone}, \text{CitEmail}$.
   - Also: $\text{AppID} \rightarrow \text{PassportNo}$ and $\text{PassportNo} \rightarrow \text{IssueDate}, \text{ExpiryDate}, \text{MRZCode}, \text{TrackingNo}$.

2. **In $R_{\text{StageVerification\_2NF}}$** (Primary Key = $\{\text{AppID}, \text{StageName}\}$):
   - $\{\text{AppID}, \text{StageName}\} \rightarrow \text{OfficerID}$
   - $\text{OfficerID} \rightarrow \text{OfficerName}, \text{OfficerBadge}, \text{OfficerStageRole}$
   - Transitive dependency: Officer details transitively depend on $\{\text{AppID}, \text{StageName}\}$ through $\text{OfficerID}$.

#### 4.3 3NF Decomposition

By extracting intermediate determinants into dedicated relations:

1. **`VerificationOffice`**:
   $$\mathbf{OfficeID} \rightarrow \text{OfficeCode}, \text{OfficeName}, \text{OfficeAddress}, \text{JurisdictionZone}$$
   *PK*: $\mathbf{OfficeID}$

2. **`Applicant`**:
   $$\mathbf{CitID} \rightarrow \text{CitName}, \text{CitDOB}, \text{CitGender}, \text{CitPhone}, \text{CitEmail}$$
   *PK*: $\mathbf{CitID}$

3. **`VerificationOfficer`**:
   $$\mathbf{OfficerID} \rightarrow \text{OfficeID}, \text{OfficerBadge}, \text{OfficerName}, \text{OfficerStageRole}$$
   *PK*: $\mathbf{OfficerID}$, *FK*: $\text{OfficeID} \rightarrow \text{VerificationOffice}(\text{OfficeID})$

4. **`IssuanceRecord`**:
   $$\mathbf{IssuanceID} \rightarrow \text{AppID}, \text{PassportNo}, \text{IssueDate}, \text{ExpiryDate}, \text{MRZCode}, \text{TrackingNo}$$
   *PK*: $\mathbf{IssuanceID}$, *Candidate Key*: $\text{PassportNo}$, *FK*: $\text{AppID} \rightarrow \text{Application}(\text{AppID})$

5. **`Application`**:
   $$\mathbf{AppID} \rightarrow \text{CitID}, \text{OfficeID}, \text{AppDate}, \text{AppType}, \text{AppStatus}$$
   *PK*: $\mathbf{AppID}$

6. **`VerificationAssignment`**:
   $$\{\mathbf{AppID}, \mathbf{StageName}\} \rightarrow \text{OfficerID}, \text{StageAssignTime}, \text{StageEndTime}, \text{StageStatus}, \text{StageRemarks}$$

---

### 5. Boyce-Codd Normal Form (BCNF)

#### 5.1 Formal Condition
A relation $R$ is in **Boyce-Codd Normal Form (BCNF)** if and only if for every non-trivial functional dependency $X \rightarrow Y$, the determinant $X$ is a **superkey**.

#### 5.2 Resolving Overlapping Candidate Keys in `VerificationAssignment`

Consider the verification assignment and scheduling table:
$$R_{\text{Assign}} = \{\text{AppID}, \text{OfficerID}, \text{StageName}, \text{ScheduledSlot}, \text{StageStatus}\}$$

##### Business Rules & Integrity Constraints:
1. **Rule 1**: For a given application and stage, exactly one officer is assigned.
   $$FD_1: \{\text{AppID}, \text{StageName}\} \rightarrow \text{OfficerID}, \text{ScheduledSlot}, \text{StageStatus}$$
2. **Rule 2**: Each officer is assigned to at most one stage evaluation for a given application, and each officer has designated interview/processing slots.
   $$FD_2: \{\text{AppID}, \text{OfficerID}\} \rightarrow \text{StageName}, \text{ScheduledSlot}, \text{StageStatus}$$
3. **Rule 3 (Specialization Certification)**: Every verification officer in the department has a fixed qualification and certified role: each officer belongs strictly to **one** stage division (e.g., Officer Sharma conducts only `POLICE_VERIFICATION`; Officer Patel conducts only `BIOMETRIC_EXAMINER`).
   $$FD_3: \text{OfficerID} \rightarrow \text{StageName}$$

##### Candidate Keys:
- $CK_1 = \{\text{AppID}, \text{StageName}\}$
- $CK_2 = \{\text{AppID}, \text{OfficerID}\}$
- Notice that both keys **overlap** on $\text{AppID}$.

##### 3NF vs BCNF Evaluation:
- Look at $FD_3: \text{OfficerID} \rightarrow \text{StageName}$.
- **Is $\text{OfficerID}$ a superkey?** No, because $\text{OfficerID}$ cannot determine $\text{AppID}$ or $\text{ScheduledSlot}$.
- **Does it satisfy 3NF?** Yes! In 3NF, the condition $X \rightarrow Y$ allows $X$ to not be a superkey *if and only if* $Y$ is a **prime attribute** (part of candidate key $CK_1$). Since $\text{StageName} \in CK_1$, $R_{\text{Assign}}$ satisfies 3NF!
- **Does it satisfy BCNF?** **NO!** BCNF removes the "prime attribute exception". In BCNF, every determinant must be a superkey without exception.

##### Anomalies in 3NF:
- If Officer Sharma's certified stage is updated or entered redundantly across 50,000 applications, updating requires updating 50,000 rows.
- If an officer has no current active assignments, we cannot record which stage they are certified to verify!

##### BCNF Decomposition:
Decompose $R_{\text{Assign}}$ into two BCNF relations:

1. **`OfficerStageCertification`**:
   $$R_{\text{Cert}}(\mathbf{OfficerID}, \text{StageName})$$
   - Functional Dependency: $\mathbf{OfficerID} \rightarrow \text{StageName}$
   - Key: $\mathbf{OfficerID}$ (Superkey! Satisfies BCNF).

2. **`ApplicationVerificationSchedule`**:
   $$R_{\text{Sched}}(\mathbf{AppID}, \mathbf{OfficerID}, \text{ScheduledSlot}, \text{StageStatus})$$
   - Candidate Key: $\{\mathbf{AppID}, \mathbf{OfficerID}\}$
   - Determinant is a superkey (Satisfies BCNF).
   - The stage type is determined losslessly via $\text{OfficerID} \rightarrow R_{\text{Cert}}$.

---

### 6. Fourth Normal Form (4NF)

#### 6.1 Formal Condition
A relation $R$ is in **Fourth Normal Form (4NF)** if and only if:
1. $R$ is in BCNF.
2. For every non-trivial **multi-valued dependency (MVD)** $X \twoheadrightarrow Y$, $X$ is a **superkey** of $R$.

#### 6.2 Identification of Multi-Valued Dependency (MVD)

In background check clearance for passport issuance, citizens must report:
1. All residential addresses occupied in the prior 5 years ($A_1, A_2, \dots$).
2. Two or more independent personal/family character references ($C_1, C_2, \dots$).

Suppose both are captured in an un-decomposed relation:
$$R_{\text{Background}}(\mathbf{ApplicantID}, \mathbf{PreviousAddress}, \mathbf{FamilyContact})$$

##### MVD Definition:
Given attributes $X, Y, Z$ partitioning $R$, $X \twoheadrightarrow Y$ means the set of $Y$ values associated with a given $X$ value is independent of the values of $Z$.

In our domain:
$$ApplicantID \twoheadrightarrow PreviousAddress \mid FamilyContact$$

##### Concrete Demonstration of Redundancy:
Suppose Applicant `APP-901` lived at 2 addresses ($A_1, A_2$) and provided 2 family references ($C_1, C_2$):

| ApplicantID | PreviousAddress | FamilyContact |
| :--- | :--- | :--- |
| `APP-901` | `10 Downing St, London` ($A_1$) | `Robert Doe (Brother)` ($C_1$) |
| `APP-901` | `10 Downing St, London` ($A_1$) | `Mary Doe (Mother)` ($C_2$) |
| `APP-901` | `24 Baker St, London` ($A_2$) | `Robert Doe (Brother)` ($C_1$) |
| `APP-901` | `24 Baker St, London` ($A_2$) | `Mary Doe (Mother)` ($C_2$) |

##### The 4NF Violation:
- For $m$ previous addresses and $n$ family references, the relation mandates $m \times n$ tuples (Cartesian product).
- Candidate Key: The entire composite triple $\{\mathbf{ApplicantID}, \mathbf{PreviousAddress}, \mathbf{FamilyContact}\}$ is the only candidate key.
- Determinant: In $ApplicantID \twoheadrightarrow PreviousAddress$, the determinant $\mathbf{ApplicantID}$ is **NOT a superkey**.
- Hence, $R_{\text{Background}}$ violates 4NF.

##### Anomalies:
1. **Insertion Anomaly**: Cannot record a newly verified previous address without simultaneously pairing it with every existing family reference.
2. **Deletion Anomaly**: If a reference contact is removed, multiple rows must be deleted; if the applicant removes their only family reference, their previous address history is accidentally deleted.

#### 6.3 4NF Decomposition (Fagin's Theorem)

According to **Fagin's Theorem (1977)**, a relation $R(X, Y, Z)$ can be losslessly decomposed into $R_1(X, Y)$ and $R_2(X, Z)$ if and only if the MVD $X \twoheadrightarrow Y \mid Z$ holds.

Decompose $R_{\text{Background}}$ into two independent 4NF relations:

1. **`ApplicantPreviousAddress`**:
   $$R_{\text{PrevAddress}}(\mathbf{AddressHistoryID}, \text{ApplicantID}, \text{StreetAddress}, \text{City}, \text{StateProvince}, \text{PostalCode}, \text{ResidedFrom}, \text{ResidedTo})$$
   - Primary Key: $\mathbf{AddressHistoryID}$ (or composite $\{\text{ApplicantID}, \text{StreetAddress}, \text{ResidedFrom}\}$)
   - Foreign Key: $\text{ApplicantID} \rightarrow \text{Applicant}(\text{ApplicantID})$

2. **`ApplicantFamilyReference`**:
   $$R_{\text{FamilyRef}}(\mathbf{ReferenceID}, \text{ApplicantID}, \text{FullName}, \text{Relationship}, \text{ContactPhone}, \text{Email})$$
   - Primary Key: $\mathbf{ReferenceID}$ (or composite $\{\text{ApplicantID}, \text{FullName}\}$)
   - Foreign Key: $\text{ApplicantID} \rightarrow \text{Applicant}(\text{ApplicantID})$

**Result**: Redundancy reduced from $m \times n$ tuples to $m + n$ tuples. Both relations are in 4NF!

---

### 7. Summary of Final 4NF Relational Schema

$$\begin{aligned}
\text{VerificationOffice} & (\mathbf{OfficeID}, \text{OfficeCode}, \text{OfficeName}, \text{OfficeAddress}, \text{JurisdictionZone}) \\
\text{Applicant} & (\mathbf{ApplicantID}, \text{FirstName}, \text{LastName}, \text{DateOfBirth}, \text{Gender}, \text{PrimaryPhone}, \text{PrimaryEmail}) \\
\text{ApplicantPreviousAddress} & (\mathbf{AddressHistoryID}, \text{ApplicantID}, \text{StreetAddress}, \text{City}, \text{PostalCode}, \text{ResidedFrom}, \text{ResidedTo}) \\
\text{ApplicantFamilyReference} & (\mathbf{ReferenceID}, \text{ApplicantID}, \text{FullName}, \text{Relationship}, \text{ContactPhone}, \text{Email}) \\
\text{VerificationOfficer} & (\mathbf{OfficerID}, \text{OfficeID}, \text{BadgeNumber}, \text{OfficerName}, \text{ClearanceLevel}, \text{AccountStatus}) \\
\text{OfficerStageCertification} & (\mathbf{OfficerID}, \text{StageName}) \\
\text{Application} & (\mathbf{ApplicationID}, \text{ApplicantID}, \text{OfficeID}, \text{AppType}, \text{SubmissionDate}, \text{CurrentStage}, \text{OverallStatus}, \text{Priority}) \\
\text{Document} & (\mathbf{DocumentID}, \text{ApplicationID}, \text{DocCategory}, \text{StorageURI}, \text{FileHashSHA256}, \text{FileSize}, \text{MimeType}, \text{UploadTime}, \text{Status}) \\
\text{BirthCertificateDoc} & (\mathbf{DocumentID}, \text{CertificateNumber}, \text{IssuingAuthority}, \text{PlaceOfBirth}, \text{RegistrationDate}) \\
\text{AddressProofDoc} & (\mathbf{DocumentID}, \text{ProofCategory}, \text{AddressLine1}, \text{City}, \text{PostalCode}, \text{ValidityPeriodMonths}) \\
\text{IdentityProofDoc} & (\mathbf{DocumentID}, \text{IDType}, \text{DocumentNumber}, \text{IssuingCountry}, \text{ExpiryDate}) \\
\text{VerificationAssignment} & (\mathbf{AssignmentID}, \text{ApplicationID}, \text{OfficerID}, \text{StageName}, \text{AssignedTime}, \text{CompletedTime}, \text{StageStatus}, \text{Remarks}) \\
\text{IssuanceRecord} & (\mathbf{IssuanceID}, \text{ApplicationID}, \text{PassportNumber}, \text{BookletType}, \text{IssueDate}, \text{ExpiryDate}, \text{MRZCode}, \text{TrackingNo})
\end{aligned}$$

---

### 8. Mathematical Proofs

#### 8.1 Proof of Lossless Join Decomposition
A decomposition of $R$ into $\{R_1, R_2\}$ is **lossless** with respect to functional dependency set $F$ if and only if:
$$(R_1 \cap R_2) \rightarrow (R_1 - R_2) \quad \text{OR} \quad (R_1 \cap R_2) \rightarrow (R_2 - R_1)$$

For the BCNF decomposition of $R_{\text{Assign}}$:
- $R_1 = \text{OfficerStageCertification}(\text{OfficerID}, \text{StageName})$
- $R_2 = \text{ApplicationVerificationSchedule}(\text{AppID}, \text{OfficerID}, \text{ScheduledSlot}, \text{StageStatus})$
- Intersection: $R_1 \cap R_2 = \{\text{OfficerID}\}$
- $R_1 - R_2 = \{\text{StageName}\}$
- Since $\text{OfficerID} \rightarrow \text{StageName}$ holds in $F$, $(R_1 \cap R_2) \rightarrow (R_1 - R_2)$ holds.
- **Q.E.D.** The join is guaranteed lossless.

#### 8.2 Proof of Dependency Preservation
- All functional dependencies $FD_1, FD_2, FD_3$ are either directly preserved on individual decomposed relations or can be enforced via inter-relational foreign key constraints without requiring costly cross-table joins during insertion.

