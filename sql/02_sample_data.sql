-- ============================================================================
-- PASSPORT / NATIONAL ID ISSUANCE AND VERIFICATION SYSTEM (ONE CITY: CHENNAI)
-- Sample Seed Data Script (Production DBMS Capstone)
-- City Focus: Chennai Metropolitan Region
-- ============================================================================

-- 1. Insert City Passport Office (3NF Extracted Entity)
INSERT INTO VerificationOffice (OfficeID, OfficeCode, OfficeName, OfficeType, JurisdictionZone, OfficeAddress, ContactPhone) VALUES
('OFF-CHE-01', 'PSK-CHE', 'Regional Passport Office (RPO) - Chennai City', 'REGIONAL_PSK', 'Chennai Metropolitan Region', 'Rayala Towers, 785 Anna Salai, Chennai, Tamil Nadu 600002', '+91-44-2851-8848');

-- 2. Insert Verification Officers stationed at Chennai City RPO (3NF Extracted Entity)
INSERT INTO VerificationOfficer (OfficerID, OfficeID, BadgeNumber, OfficerName, OfficerRole, ClearanceLevel, AccountStatus) VALUES
('OFFICER-101', 'OFF-CHE-01', 'BDG-CHE-101', 'R. Sundaram', 'SCRUTINY_OFFICER', 2, 'ACTIVE'),
('OFFICER-102', 'OFF-CHE-01', 'BDG-CHE-102', 'Meenakshi Raman', 'SCRUTINY_OFFICER', 2, 'ACTIVE'),
('OFFICER-201', 'OFF-CHE-01', 'BDG-CHE-201', 'Insp. K. Vijayakumar', 'POLICE_VERIFIER', 3, 'ACTIVE'),
('OFFICER-202', 'OFF-CHE-01', 'BDG-CHE-202', 'Insp. Anitha Selvan', 'POLICE_VERIFIER', 3, 'ACTIVE'),
('OFFICER-301', 'OFF-CHE-01', 'BDG-CHE-301', 'S. Karthik', 'BIOMETRIC_EXAMINER', 2, 'ACTIVE'),
('OFFICER-302', 'OFF-CHE-01', 'BDG-CHE-302', 'Priya Natarajan', 'BIOMETRIC_EXAMINER', 2, 'ACTIVE'),
('OFFICER-401', 'OFF-CHE-01', 'BDG-CHE-401', 'Dr. M. Balasubramanian', 'GRANTING_SUPERINTENDENT', 4, 'ACTIVE'),
('OFFICER-402', 'OFF-CHE-01', 'BDG-CHE-402', 'S. Revathi', 'GRANTING_SUPERINTENDENT', 4, 'ACTIVE');

-- 3. Insert BCNF Officer Stage Certifications (Resolves OfficerID -> CertifiedStage)
INSERT INTO OfficerStageCertification (OfficerID, CertifiedStage, CertificationDate) VALUES
('OFFICER-101', 'DOCUMENT_VERIFICATION', '2023-01-15'),
('OFFICER-102', 'DOCUMENT_VERIFICATION', '2023-05-20'),
('OFFICER-201', 'POLICE_VERIFICATION', '2022-06-10'),
('OFFICER-202', 'POLICE_VERIFICATION', '2022-11-04'),
('OFFICER-301', 'BIOMETRICS', '2023-03-20'),
('OFFICER-302', 'BIOMETRICS', '2023-08-14'),
('OFFICER-401', 'FINAL_APPROVAL', '2021-11-01'),
('OFFICER-402', 'FINAL_APPROVAL', '2022-02-18');

-- 4. Insert Seed Applicants (Residents of Chennai City)
INSERT INTO Applicant (ApplicantID, NationalIdentityNo, FirstName, LastName, DateOfBirth, Gender, PrimaryEmail, PrimaryPhone, CurrentAddressLine, City, StateProvince, PostalCode, CountryCode) VALUES
('CIT-CHE-001', 'AADHAAR-8901-2211', 'Aravind', 'Swaminathan', '1992-04-12', 'MALE', 'aravind.swami@example.in', '+91-98401-22331', 'No. 14, 2nd Cross Street, T. Nagar', 'Chennai', 'Tamil Nadu', '600017', 'IND'),
('CIT-CHE-002', 'AADHAAR-8901-2222', 'Deepika', 'Venkatesh', '1995-08-23', 'FEMALE', 'deepika.v@example.in', '+91-94440-33442', 'Flat 4B, Emerald Apts, 3rd Avenue, Anna Nagar', 'Chennai', 'Tamil Nadu', '600040', 'IND'),
('CIT-CHE-003', 'AADHAAR-8901-2233', 'Karthikeyan', 'Murugan', '1989-11-30', 'MALE', 'karthik.m@example.in', '+91-98410-44553', 'Plot 88, 4th Main Road, Gandhi Nagar, Adyar', 'Chennai', 'Tamil Nadu', '600020', 'IND'),
('CIT-CHE-004', 'AADHAAR-8901-2244', 'Samyuktha', 'Radhakrishnan', '1998-02-17', 'FEMALE', 'samyuktha.r@example.in', '+91-97890-55664', 'New No. 27, Luz Church Road, Mylapore', 'Chennai', 'Tamil Nadu', '600004', 'IND'),
('CIT-CHE-005', 'AADHAAR-8901-2255', 'Goutham', 'Rajendran', '1994-06-05', 'MALE', 'goutham.raj@example.in', '+91-98840-66775', 'No. 5/12, 100 Feet Road, Velachery', 'Chennai', 'Tamil Nadu', '600042', 'IND');

-- 5. Insert 4NF Decomposed Entity 1: Previous Addresses (Resolves MVD: ApplicantID ->> PrevAddress)
INSERT INTO ApplicantPreviousAddress (AddressHistoryID, ApplicantID, StreetAddress, City, StateProvince, PostalCode, ResidedFrom, ResidedTo) VALUES
('ADDR-CHE-001', 'CIT-CHE-001', 'No. 45, Eldams Road, Alwarpet', 'Chennai', 'Tamil Nadu', '600018', '2021-01-01', '2023-05-31'),
('ADDR-CHE-002', 'CIT-CHE-001', 'No. 8, Nageswara Road, Nungambakkam', 'Chennai', 'Tamil Nadu', '600034', '2023-06-01', '2025-08-31'),
('ADDR-CHE-003', 'CIT-CHE-002', 'No. 12, 1st Cross, Besant Nagar', 'Chennai', 'Tamil Nadu', '600090', '2020-09-01', '2024-03-31'),
('ADDR-CHE-004', 'CIT-CHE-003', 'Plot 10, GST Road, Tambaram', 'Chennai', 'Tamil Nadu', '600045', '2022-01-01', '2024-12-31'),
('ADDR-CHE-005', 'CIT-CHE-004', 'No. 33, Harrington Road, Chetpet', 'Chennai', 'Tamil Nadu', '600031', '2022-08-01', '2025-01-15');

-- 6. Insert 4NF Decomposed Entity 2: Family References (Resolves MVD: ApplicantID ->> FamilyRef)
INSERT INTO ApplicantFamilyReference (ReferenceID, ApplicantID, FullName, Relationship, ContactPhone, Email) VALUES
('REF-CHE-001', 'CIT-CHE-001', 'S. Narayanan', 'Father', '+91-98401-99881', 'narayanan.s@example.in'),
('REF-CHE-002', 'CIT-CHE-001', 'Kavitha Swaminathan', 'Sister', '+91-98401-99882', 'kavitha.s@example.in'),
('REF-CHE-003', 'CIT-CHE-002', 'Venkatesh Raghavan', 'Father', '+91-94440-88771', 'venkatesh.r@example.in'),
('REF-CHE-004', 'CIT-CHE-002', 'Anuradha Venkatesh', 'Mother', '+91-94440-88772', 'anuradha.v@example.in'),
('REF-CHE-005', 'CIT-CHE-003', 'Suresh Murugan', 'Brother', '+91-98410-77661', 'suresh.m@example.in'),
('REF-CHE-006', 'CIT-CHE-004', 'Dr. S. Radhakrishnan', 'Father', '+91-97890-66551', 'radhakrishnan.s@example.in'),
('REF-CHE-007', 'CIT-CHE-005', 'Nandhini Rajendran', 'Sister', '+91-98840-55441', 'nandhini.r@example.in');

-- 7. Insert Applications (Stationed at Chennai RPO)
INSERT INTO Application (ApplicationID, ApplicantID, OfficeID, ApplicationType, SubmissionTimestamp, CurrentStage, OverallStatus, Priority) VALUES
('APP-2026-CHE-001', 'CIT-CHE-001', 'OFF-CHE-01', 'FRESH', '2026-01-05 09:30:00', 'ISSUED', 'CLEARED', 'NORMAL'),
('APP-2026-CHE-002', 'CIT-CHE-002', 'OFF-CHE-01', 'FRESH', '2026-01-10 11:15:00', 'ISSUED', 'CLEARED', 'HIGH'),
('APP-2026-CHE-003', 'CIT-CHE-003', 'OFF-CHE-01', 'REISSUE', '2026-01-15 14:00:00', 'POLICE_VERIFICATION', 'IN_PROGRESS', 'NORMAL'),
('APP-2026-CHE-004', 'CIT-CHE-004', 'OFF-CHE-01', 'TATKAAL_EXPEDITED', '2026-01-20 10:45:00', 'FINAL_APPROVAL', 'IN_PROGRESS', 'HIGH'),
('APP-2026-CHE-005', 'CIT-CHE-005', 'OFF-CHE-01', 'FRESH', '2026-01-25 16:20:00', 'DOCUMENT_VERIFICATION', 'IN_PROGRESS', 'NORMAL');

-- 8. Insert Weak Entity Documents & Specialized Subclasses
-- Documents for APP-2026-CHE-001
INSERT INTO Document (DocumentID, ApplicationID, DocCategory, StorageURI, FileHashSHA256, FileSize, MimeType, UploadTimestamp, VerificationStatus) VALUES
('DOC-CHE-001-A', 'APP-2026-CHE-001', 'BIRTH_PROOF', 's3://passport-vault/chennai/2026/01/APP-001/birth_cert.pdf', 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 1420500, 'application/pdf', '2026-01-05 09:35:00', 'VALID'),
('DOC-CHE-001-B', 'APP-2026-CHE-001', 'ADDRESS_PROOF', 's3://passport-vault/chennai/2026/01/APP-001/tneb_bill.pdf', '7d793037a0760186574b0282f2f435e7080b06b240ffec4487b32219c6e3b567', 895400, 'application/pdf', '2026-01-05 09:36:00', 'VALID'),
('DOC-CHE-001-C', 'APP-2026-CHE-001', 'IDENTITY_PROOF', 's3://passport-vault/chennai/2026/01/APP-001/driving_lic.jpg', '5f4dcc3b5aa765d61d8327deb882cf992b95bc681b8d6f8510f8a9e7f41f8742', 2150000, 'image/jpeg', '2026-01-05 09:37:00', 'VALID');

INSERT INTO BirthCertificateDoc (DocumentID, CertificateNumber, IssuingAuthority, PlaceOfBirth, RegistrationDate) VALUES
('DOC-CHE-001-A', 'BC-TN-CHE-1992-0481', 'Greater Chennai Corporation Health Dept', 'Triplicane, Chennai', '1992-04-18');

INSERT INTO AddressProofDoc (DocumentID, ProofCategory, AddressLine1, City, PostalCode, ValidityPeriodMonths) VALUES
('DOC-CHE-001-B', 'UTILITY_ELECTRICITY', 'No. 14, 2nd Cross Street, T. Nagar', 'Chennai', '600017', 3);

INSERT INTO IdentityProofDoc (DocumentID, IDType, DocumentNumber, IssuingCountry, ExpiryDate) VALUES
('DOC-CHE-001-C', 'DRIVING_LICENSE', 'DL-TN-09-1992-00441', 'IND', '2032-04-12');

-- Documents for APP-2026-CHE-002
INSERT INTO Document (DocumentID, ApplicationID, DocCategory, StorageURI, FileHashSHA256, FileSize, MimeType, UploadTimestamp, VerificationStatus) VALUES
('DOC-CHE-002-A', 'APP-2026-CHE-002', 'BIRTH_PROOF', 's3://passport-vault/chennai/2026/01/APP-002/birth_cert.pdf', '01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b', 1230000, 'application/pdf', '2026-01-10 11:20:00', 'VALID'),
('DOC-CHE-002-B', 'APP-2026-CHE-002', 'ADDRESS_PROOF', 's3://passport-vault/chennai/2026/01/APP-002/lease_agreement.pdf', '68eacb97d86f0c4621fa2b0e17eab49ae913170e5880796a0716647aaec6e8d7', 3120000, 'application/pdf', '2026-01-10 11:21:00', 'VALID');

INSERT INTO BirthCertificateDoc (DocumentID, CertificateNumber, IssuingAuthority, PlaceOfBirth, RegistrationDate) VALUES
('DOC-CHE-002-A', 'BC-TN-CHE-1995-1102', 'Greater Chennai Corporation', 'Kilpauk, Chennai', '1995-09-01');

INSERT INTO AddressProofDoc (DocumentID, ProofCategory, AddressLine1, City, PostalCode, ValidityPeriodMonths) VALUES
('DOC-CHE-002-B', 'RENTAL_AGREEMENT', 'Flat 4B, Emerald Apts, Anna Nagar', 'Chennai', '600040', 12);

-- 9. Insert Verification Assignments (Lifecycle Tracking)
-- App 1: Cleared
INSERT INTO VerificationAssignment (AssignmentID, ApplicationID, OfficerID, StageName, AssignedTimestamp, CompletedTimestamp, StageStatus, DecisionRemarks, DigitalSignatureHash) VALUES
('ASN-CHE-001', 'APP-2026-CHE-001', 'OFFICER-101', 'DOCUMENT_VERIFICATION', '2026-01-05 10:00:00', '2026-01-05 14:30:00', 'CLEARED', 'Greater Chennai Corp Birth Cert & TNEB bill verified authentic.', 'sig-che-101-001'),
('ASN-CHE-002', 'APP-2026-CHE-001', 'OFFICER-201', 'POLICE_VERIFICATION', '2026-01-05 15:00:00', '2026-01-07 11:00:00', 'CLEARED', 'No adverse criminal history. Greater Chennai Police field report clear.', 'sig-che-201-002'),
('ASN-CHE-003', 'APP-2026-CHE-001', 'OFFICER-301', 'BIOMETRICS', '2026-01-08 09:00:00', '2026-01-08 10:15:00', 'CLEARED', 'Ten fingerprints and dual iris scans enrolled and deduplicated.', 'sig-che-301-003'),
('ASN-CHE-004', 'APP-2026-CHE-001', 'OFFICER-401', 'FINAL_APPROVAL', '2026-01-08 11:00:00', '2026-01-08 13:45:00', 'CLEARED', 'Superintendent review approved. Regular 36-page booklet granted.', 'sig-che-401-004');

-- App 2: Cleared
INSERT INTO VerificationAssignment (AssignmentID, ApplicationID, OfficerID, StageName, AssignedTimestamp, CompletedTimestamp, StageStatus, DecisionRemarks, DigitalSignatureHash) VALUES
('ASN-CHE-005', 'APP-2026-CHE-002', 'OFFICER-102', 'DOCUMENT_VERIFICATION', '2026-01-10 12:00:00', '2026-01-10 15:00:00', 'CLEARED', 'Anna Nagar registered lease and certificates verified.', 'sig-che-102-005'),
('ASN-CHE-006', 'APP-2026-CHE-002', 'OFFICER-202', 'POLICE_VERIFICATION', '2026-01-11 08:30:00', '2026-01-12 14:00:00', 'CLEARED', 'Anna Nagar Police Station field verification clear.', 'sig-che-202-006'),
('ASN-CHE-007', 'APP-2026-CHE-002', 'OFFICER-302', 'BIOMETRICS', '2026-01-13 10:00:00', '2026-01-13 11:00:00', 'CLEARED', 'Biometrics captured successfully.', 'sig-che-302-007'),
('ASN-CHE-008', 'APP-2026-CHE-002', 'OFFICER-402', 'FINAL_APPROVAL', '2026-01-13 13:00:00', '2026-01-13 14:30:00', 'CLEARED', 'Tatkaal expedited clearance granted.', 'sig-che-402-008');

-- App 3: Police Verification In Progress
INSERT INTO VerificationAssignment (AssignmentID, ApplicationID, OfficerID, StageName, AssignedTimestamp, CompletedTimestamp, StageStatus, DecisionRemarks, DigitalSignatureHash) VALUES
('ASN-CHE-009', 'APP-2026-CHE-003', 'OFFICER-101', 'DOCUMENT_VERIFICATION', '2026-01-15 14:30:00', '2026-01-16 10:00:00', 'CLEARED', 'Adyar address renewal verified.', 'sig-che-101-009'),
('ASN-CHE-010', 'APP-2026-CHE-003', 'OFFICER-201', 'POLICE_VERIFICATION', '2026-01-16 11:00:00', NULL, 'IN_PROGRESS', 'Awaiting field clearance from J-4 Adyar Police Station.', NULL);

-- App 4: Final Approval In Progress
INSERT INTO VerificationAssignment (AssignmentID, ApplicationID, OfficerID, StageName, AssignedTimestamp, CompletedTimestamp, StageStatus, DecisionRemarks, DigitalSignatureHash) VALUES
('ASN-CHE-011', 'APP-2026-CHE-004', 'OFFICER-102', 'DOCUMENT_VERIFICATION', '2026-01-20 11:00:00', '2026-01-20 13:00:00', 'CLEARED', 'Tatkaal documents verified.', 'sig-che-102-011'),
('ASN-CHE-012', 'APP-2026-CHE-004', 'OFFICER-202', 'POLICE_VERIFICATION', '2026-01-20 13:30:00', '2026-01-21 09:30:00', 'CLEARED', 'Mylapore field check clear.', 'sig-che-202-012'),
('ASN-CHE-013', 'APP-2026-CHE-004', 'OFFICER-301', 'BIOMETRICS', '2026-01-21 10:30:00', '2026-01-21 11:15:00', 'CLEARED', 'Biometrics verified.', 'sig-che-301-013'),
('ASN-CHE-014', 'APP-2026-CHE-004', 'OFFICER-401', 'FINAL_APPROVAL', '2026-01-21 12:00:00', NULL, 'IN_PROGRESS', 'Superintendent final review in progress.', NULL);

-- App 5: Scrutiny Desk Assigned
INSERT INTO VerificationAssignment (AssignmentID, ApplicationID, OfficerID, StageName, AssignedTimestamp, CompletedTimestamp, StageStatus, DecisionRemarks, DigitalSignatureHash) VALUES
('ASN-CHE-015', 'APP-2026-CHE-005', 'OFFICER-101', 'DOCUMENT_VERIFICATION', '2026-01-25 16:30:00', NULL, 'ASSIGNED', 'Queued for Velachery citizen scrutiny.', NULL);

-- 10. Insert Issuance Records for Cleared Applications (Culminating 1:1 Entity)
INSERT INTO IssuanceRecord (IssuanceID, ApplicationID, PassportNumber, BookletType, IssueDate, ExpiryDate, MRZCode, DispatchTrackingNo, DeliveryStatus) VALUES
('ISSUE-CHE-001', 'APP-2026-CHE-001', 'Z98234101A', '36_PAGES', '2026-01-09', '2036-01-08', 'P<INDPASSPORT<<ARAVIND<<<<<<<<<<<<<<<<<<<<<<<Z98234101A6IND9204128M3601088<<<<<<<<<<<<<<04', 'IN-POST-CHE-991823', 'DISPATCHED'),
('ISSUE-CHE-002', 'APP-2026-CHE-002', 'Z44109822B', '60_PAGES', '2026-01-14', '2036-01-13', 'P<INDPASSPORT<<DEEPIKA<<<<<<<<<<<<<<<<<<<<<<<Z44109822B8IND9508234F3601138<<<<<<<<<<<<<<02', 'IN-POST-CHE-772183', 'DELIVERED');
