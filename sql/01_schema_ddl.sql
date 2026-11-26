-- ============================================================================
-- PASSPORT / NATIONAL ID ISSUANCE AND VERIFICATION SYSTEM
-- Module 1 & 2 DDL: 4NF & BCNF Normalized Schema with Weak Entities & Specialization
-- PostgreSQL / ANSI SQL Production Compatible DDL
-- ============================================================================

-- Drop existing tables in reverse dependency order
DROP TABLE IF EXISTS IssuanceRecord CASCADE;
DROP TABLE IF EXISTS VerificationAssignment CASCADE;
DROP TABLE IF EXISTS IdentityProofDoc CASCADE;
DROP TABLE IF EXISTS AddressProofDoc CASCADE;
DROP TABLE IF EXISTS BirthCertificateDoc CASCADE;
DROP TABLE IF EXISTS Document CASCADE;
DROP TABLE IF EXISTS Application CASCADE;
DROP TABLE IF EXISTS OfficerStageCertification CASCADE;
DROP TABLE IF EXISTS VerificationOfficer CASCADE;
DROP TABLE IF EXISTS ApplicantFamilyReference CASCADE;
DROP TABLE IF EXISTS ApplicantPreviousAddress CASCADE;
DROP TABLE IF EXISTS Applicant CASCADE;
DROP TABLE IF EXISTS VerificationOffice CASCADE;

-- ----------------------------------------------------------------------------
-- 1. ADMINISTRATIVE OFFICE ENTITY (3NF)
-- ----------------------------------------------------------------------------
CREATE TABLE VerificationOffice (
    OfficeID VARCHAR(36) PRIMARY KEY,
    OfficeCode VARCHAR(10) NOT NULL UNIQUE,
    OfficeName VARCHAR(100) NOT NULL,
    OfficeType VARCHAR(30) NOT NULL CHECK (OfficeType IN ('REGIONAL_PSK', 'CONSULAR_CENTER', 'POLICE_HQ', 'PRINTING_FACILITY')),
    JurisdictionZone VARCHAR(50) NOT NULL,
    OfficeAddress VARCHAR(255) NOT NULL,
    ContactPhone VARCHAR(20) NOT NULL,
    CreatedAt TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ----------------------------------------------------------------------------
-- 2. APPLICANT (CITIZEN) ENTITY (3NF)
-- ----------------------------------------------------------------------------
CREATE TABLE Applicant (
    ApplicantID VARCHAR(36) PRIMARY KEY,
    NationalIdentityNo VARCHAR(20) NOT NULL UNIQUE,
    FirstName VARCHAR(50) NOT NULL,
    LastName VARCHAR(50) NOT NULL,
    DateOfBirth DATE NOT NULL,
    Gender VARCHAR(10) NOT NULL CHECK (Gender IN ('MALE', 'FEMALE', 'OTHER')),
    PrimaryEmail VARCHAR(100) NOT NULL UNIQUE,
    PrimaryPhone VARCHAR(20) NOT NULL,
    CurrentAddressLine VARCHAR(255) NOT NULL,
    City VARCHAR(50) NOT NULL,
    StateProvince VARCHAR(50) NOT NULL,
    PostalCode VARCHAR(20) NOT NULL,
    CountryCode CHAR(3) NOT NULL DEFAULT 'USA',
    CreatedAt TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ----------------------------------------------------------------------------
-- 3. 4NF DECOMPOSED ENTITY 1: PREVIOUS ADDRESSES (Resolves MVD: ApplicantID ->> PrevAddress)
-- ----------------------------------------------------------------------------
CREATE TABLE ApplicantPreviousAddress (
    AddressHistoryID VARCHAR(36) PRIMARY KEY,
    ApplicantID VARCHAR(36) NOT NULL,
    StreetAddress VARCHAR(255) NOT NULL,
    City VARCHAR(50) NOT NULL,
    StateProvince VARCHAR(50) NOT NULL,
    PostalCode VARCHAR(20) NOT NULL,
    ResidedFrom DATE NOT NULL,
    ResidedTo DATE NOT NULL,
    CONSTRAINT fk_prev_addr_applicant FOREIGN KEY (ApplicantID) 
        REFERENCES Applicant(ApplicantID) ON DELETE CASCADE,
    CONSTRAINT chk_resided_dates CHECK (ResidedTo >= ResidedFrom)
);

-- ----------------------------------------------------------------------------
-- 4. 4NF DECOMPOSED ENTITY 2: FAMILY REFERENCES (Resolves MVD: ApplicantID ->> FamilyRef)
-- ----------------------------------------------------------------------------
CREATE TABLE ApplicantFamilyReference (
    ReferenceID VARCHAR(36) PRIMARY KEY,
    ApplicantID VARCHAR(36) NOT NULL,
    FullName VARCHAR(100) NOT NULL,
    Relationship VARCHAR(30) NOT NULL,
    ContactPhone VARCHAR(20) NOT NULL,
    Email VARCHAR(100),
    CONSTRAINT fk_family_ref_applicant FOREIGN KEY (ApplicantID) 
        REFERENCES Applicant(ApplicantID) ON DELETE CASCADE
);

-- ----------------------------------------------------------------------------
-- 5. VERIFICATION OFFICER ENTITY (3NF)
-- ----------------------------------------------------------------------------
CREATE TABLE VerificationOfficer (
    OfficerID VARCHAR(36) PRIMARY KEY,
    OfficeID VARCHAR(36) NOT NULL,
    BadgeNumber VARCHAR(20) NOT NULL UNIQUE,
    OfficerName VARCHAR(100) NOT NULL,
    OfficerRole VARCHAR(40) NOT NULL CHECK (OfficerRole IN ('SCRUTINY_OFFICER', 'POLICE_VERIFIER', 'BIOMETRIC_EXAMINER', 'GRANTING_SUPERINTENDENT')),
    ClearanceLevel INT NOT NULL CHECK (ClearanceLevel BETWEEN 1 AND 4),
    AccountStatus VARCHAR(20) NOT NULL DEFAULT 'ACTIVE' CHECK (AccountStatus IN ('ACTIVE', 'SUSPENDED', 'ON_LEAVE')),
    CONSTRAINT fk_officer_office FOREIGN KEY (OfficeID) 
        REFERENCES VerificationOffice(OfficeID) ON DELETE RESTRICT
);

-- ----------------------------------------------------------------------------
-- 6. BCNF DECOMPOSED ENTITY: OFFICER STAGE CERTIFICATION (Resolves OfficerID -> StageName)
-- ----------------------------------------------------------------------------
CREATE TABLE OfficerStageCertification (
    OfficerID VARCHAR(36) PRIMARY KEY,
    CertifiedStage VARCHAR(40) NOT NULL CHECK (CertifiedStage IN ('DOCUMENT_VERIFICATION', 'POLICE_VERIFICATION', 'BIOMETRICS', 'FINAL_APPROVAL')),
    CertificationDate DATE NOT NULL,
    CONSTRAINT fk_cert_officer FOREIGN KEY (OfficerID) 
        REFERENCES VerificationOfficer(OfficerID) ON DELETE CASCADE
);

-- ----------------------------------------------------------------------------
-- 7. APPLICATION TRANSACTION ENTITY
-- ----------------------------------------------------------------------------
CREATE TABLE Application (
    ApplicationID VARCHAR(36) PRIMARY KEY,
    ApplicantID VARCHAR(36) NOT NULL,
    OfficeID VARCHAR(36) NOT NULL,
    ApplicationType VARCHAR(20) NOT NULL CHECK (ApplicationType IN ('FRESH', 'REISSUE', 'TATKAAL_EXPEDITED', 'DIPLOMATIC')),
    SubmissionTimestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CurrentStage VARCHAR(30) NOT NULL CHECK (CurrentStage IN ('SUBMITTED', 'DOCUMENT_VERIFICATION', 'POLICE_VERIFICATION', 'BIOMETRICS', 'FINAL_APPROVAL', 'ISSUED', 'REJECTED')),
    OverallStatus VARCHAR(20) NOT NULL DEFAULT 'IN_PROGRESS' CHECK (OverallStatus IN ('IN_PROGRESS', 'CLEARED', 'REJECTED', 'SUSPENDED')),
    Priority VARCHAR(10) NOT NULL DEFAULT 'NORMAL' CHECK (Priority IN ('NORMAL', 'HIGH')),
    CONSTRAINT fk_app_applicant FOREIGN KEY (ApplicantID) 
        REFERENCES Applicant(ApplicantID) ON DELETE RESTRICT,
    CONSTRAINT fk_app_office FOREIGN KEY (OfficeID) 
        REFERENCES VerificationOffice(OfficeID) ON DELETE RESTRICT
);

-- ----------------------------------------------------------------------------
-- 8. WEAK ENTITY: DOCUMENT (Dependent on Application)
-- ----------------------------------------------------------------------------
CREATE TABLE Document (
    DocumentID VARCHAR(36) PRIMARY KEY,
    ApplicationID VARCHAR(36) NOT NULL,
    DocCategory VARCHAR(30) NOT NULL CHECK (DocCategory IN ('BIRTH_PROOF', 'ADDRESS_PROOF', 'IDENTITY_PROOF')),
    StorageURI VARCHAR(512) NOT NULL,
    FileHashSHA256 CHAR(64) NOT NULL,
    FileSize INT NOT NULL CHECK (FileSize > 0),
    MimeType VARCHAR(50) NOT NULL CHECK (MimeType IN ('application/pdf', 'image/jpeg', 'image/png')),
    UploadTimestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    VerificationStatus VARCHAR(20) NOT NULL DEFAULT 'PENDING' CHECK (VerificationStatus IN ('PENDING', 'VALID', 'SUSPECT_FRAUD', 'REJECTED')),
    -- Identifying relationship: Weak entity existence dependency
    CONSTRAINT fk_doc_application FOREIGN KEY (ApplicationID) 
        REFERENCES Application(ApplicationID) ON DELETE CASCADE,
    -- Unique constraint ensuring at most one document per category per application
    CONSTRAINT uk_app_doc_category UNIQUE (ApplicationID, DocCategory)
);

-- ----------------------------------------------------------------------------
-- 9. SPECIALIZED SUBCLASS TABLES (Disjoint, Total Specialization)
-- ----------------------------------------------------------------------------

-- Subclass 1: Birth Certificate
CREATE TABLE BirthCertificateDoc (
    DocumentID VARCHAR(36) PRIMARY KEY,
    CertificateNumber VARCHAR(50) NOT NULL UNIQUE,
    IssuingAuthority VARCHAR(100) NOT NULL,
    PlaceOfBirth VARCHAR(100) NOT NULL,
    RegistrationDate DATE NOT NULL,
    CONSTRAINT fk_birth_doc FOREIGN KEY (DocumentID) 
        REFERENCES Document(DocumentID) ON DELETE CASCADE
);

-- Subclass 2: Address Proof
CREATE TABLE AddressProofDoc (
    DocumentID VARCHAR(36) PRIMARY KEY,
    ProofCategory VARCHAR(40) NOT NULL CHECK (ProofCategory IN ('UTILITY_ELECTRICITY', 'WATER_BILL', 'RENTAL_AGREEMENT', 'BANK_STATEMENT')),
    AddressLine1 VARCHAR(255) NOT NULL,
    City VARCHAR(50) NOT NULL,
    PostalCode VARCHAR(20) NOT NULL,
    ValidityPeriodMonths INT NOT NULL CHECK (ValidityPeriodMonths > 0),
    CONSTRAINT fk_address_doc FOREIGN KEY (DocumentID) 
        REFERENCES Document(DocumentID) ON DELETE CASCADE
);

-- Subclass 3: Identity Proof
CREATE TABLE IdentityProofDoc (
    DocumentID VARCHAR(36) PRIMARY KEY,
    IDType VARCHAR(40) NOT NULL CHECK (IDType IN ('DRIVING_LICENSE', 'VOTER_ID', 'TAX_PAN', 'MILITARY_ID')),
    DocumentNumber VARCHAR(50) NOT NULL,
    IssuingCountry CHAR(3) NOT NULL DEFAULT 'USA',
    ExpiryDate DATE NOT NULL,
    CONSTRAINT fk_identity_doc FOREIGN KEY (DocumentID) 
        REFERENCES Document(DocumentID) ON DELETE CASCADE
);

-- ----------------------------------------------------------------------------
-- 10. VERIFICATION ASSIGNMENT & STAGE TRACKING ENTITY
-- ----------------------------------------------------------------------------
CREATE TABLE VerificationAssignment (
    AssignmentID VARCHAR(36) PRIMARY KEY,
    ApplicationID VARCHAR(36) NOT NULL,
    OfficerID VARCHAR(36) NOT NULL,
    StageName VARCHAR(40) NOT NULL CHECK (StageName IN ('DOCUMENT_VERIFICATION', 'POLICE_VERIFICATION', 'BIOMETRICS', 'FINAL_APPROVAL')),
    AssignedTimestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CompletedTimestamp TIMESTAMP,
    StageStatus VARCHAR(20) NOT NULL DEFAULT 'ASSIGNED' CHECK (StageStatus IN ('ASSIGNED', 'IN_PROGRESS', 'CLEARED', 'FLAGGED_ADVERSE', 'REJECTED')),
    DecisionRemarks TEXT,
    DigitalSignatureHash CHAR(64),
    CONSTRAINT fk_assign_app FOREIGN KEY (ApplicationID) 
        REFERENCES Application(ApplicationID) ON DELETE CASCADE,
    CONSTRAINT fk_assign_officer FOREIGN KEY (OfficerID) 
        REFERENCES VerificationOfficer(OfficerID) ON DELETE RESTRICT,
    CONSTRAINT chk_completion_time CHECK (CompletedTimestamp IS NULL OR CompletedTimestamp >= AssignedTimestamp)
);

-- ----------------------------------------------------------------------------
-- 11. ISSUANCE RECORD ENTITY (1:1 with Application)
-- ----------------------------------------------------------------------------
CREATE TABLE IssuanceRecord (
    IssuanceID VARCHAR(36) PRIMARY KEY,
    ApplicationID VARCHAR(36) NOT NULL UNIQUE,
    PassportNumber VARCHAR(12) NOT NULL UNIQUE,
    BookletType VARCHAR(15) NOT NULL CHECK (BookletType IN ('36_PAGES', '60_PAGES')),
    IssueDate DATE NOT NULL,
    ExpiryDate DATE NOT NULL,
    MRZCode VARCHAR(90) NOT NULL,
    DispatchTrackingNo VARCHAR(30) NOT NULL UNIQUE,
    DeliveryStatus VARCHAR(20) NOT NULL DEFAULT 'PRINTED' CHECK (DeliveryStatus IN ('PRINTED', 'DISPATCHED', 'IN_TRANSIT', 'DELIVERED')),
    CONSTRAINT fk_issue_app FOREIGN KEY (ApplicationID) 
        REFERENCES Application(ApplicationID) ON DELETE RESTRICT,
    CONSTRAINT chk_validity_period CHECK (ExpiryDate > IssueDate)
);

-- ============================================================================
-- MODULE 3: INDEXING DEFINITIONS
-- ============================================================================

-- 1. Composite B+Tree Index for tracking individual application lifecycle
CREATE INDEX idx_app_composite_lifecycle 
ON Application (ApplicationID, CurrentStage, SubmissionTimestamp);

-- 2. Stage-Workload Queue B+Tree Index for pending stages and priority ordering
CREATE INDEX idx_stage_workload_queue 
ON Application (CurrentStage, SubmissionTimestamp, Priority);

-- 3. Document Deduplication Index (Content-Addressable Storage lookup)
CREATE INDEX idx_document_hash 
ON Document (FileHashSHA256);

-- 4. Covering Index for Stage Performance Analytics (Query 1 optimization)
CREATE INDEX idx_verif_stage_perf_covering 
ON VerificationAssignment (StageStatus, CompletedTimestamp, AssignedTimestamp, ApplicationID, StageName);

-- 5. Covering Index for Officer Workload Analytics (Query 2 optimization)
CREATE INDEX idx_verif_officer_perf_covering 
ON VerificationAssignment (OfficerID, StageStatus, CompletedTimestamp, AssignedTimestamp);

