#!/usr/bin/env python3
"""
Generates static/data_snapshot.json from passport_system.db
so the frontend works seamlessly on static hosts like Netlify.
"""

import json
import os
import sqlite3

DB_PATH = "passport_system.db"
OUT_PATH = os.path.join("static", "data_snapshot.json")


def export_snapshot():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # 1. Stats
    cur.execute("SELECT COUNT(*) FROM Application")
    total_apps = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM Application WHERE OverallStatus = 'CLEARED' OR CurrentStage = 'ISSUED'")
    issued_apps = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM Application WHERE OverallStatus = 'IN_PROGRESS'")
    in_progress_apps = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM Application WHERE OverallStatus = 'REJECTED'")
    rejected_apps = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM Document")
    total_docs = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM VerificationAssignment")
    total_assignments = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM VerificationOfficer WHERE AccountStatus = 'ACTIVE'")
    active_officers = cur.fetchone()[0]

    stats = {
        "city": "Chennai Metropolitan Region",
        "officeName": "Regional Passport Office (RPO) - Chennai City",
        "totalApplications": total_apps,
        "issuedPassports": issued_apps,
        "inProgress": in_progress_apps,
        "rejected": rejected_apps,
        "totalDocuments": total_docs,
        "stagesLogged": total_assignments,
        "activeOfficers": active_officers,
    }

    # 2. Stage Analytics
    cur.execute("""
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
            WHERE StageStatus = 'CLEARED' AND CompletedTimestamp IS NOT NULL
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
        ORDER BY AvgProcessingHours DESC
    """)
    stage_analytics = [dict(r) for r in cur.fetchall()]

    # 3. Officer Workload
    cur.execute("""
        WITH OfficerStageMetrics AS (
            SELECT
                OfficerID,
                COUNT(*) AS TotalAssigned,
                COUNT(CASE WHEN StageStatus = 'CLEARED' THEN 1 END) AS TotalCleared,
                COUNT(CASE WHEN StageStatus = 'FLAGGED_ADVERSE' THEN 1 END) AS TotalFlaggedAdverse,
                COUNT(CASE WHEN StageStatus IN ('ASSIGNED', 'IN_PROGRESS') THEN 1 END) AS ActiveBacklog,
                ROUND(AVG(
                    CASE WHEN StageStatus = 'CLEARED' AND CompletedTimestamp IS NOT NULL
                    THEN ((julianday(CompletedTimestamp) - julianday(AssignedTimestamp)) * 24.0) END
                ), 2) AS AvgTurnaroundHours
            FROM VerificationAssignment
            GROUP BY OfficerID
        )
        SELECT
            off.OfficerID, off.BadgeNumber, off.OfficerName, off.OfficerRole, vof.OfficeName,
            COALESCE(osm.TotalAssigned, 0) AS TotalAssigned,
            COALESCE(osm.TotalCleared, 0) AS TotalCleared,
            COALESCE(osm.TotalFlaggedAdverse, 0) AS TotalFlaggedAdverse,
            COALESCE(osm.ActiveBacklog, 0) AS ActiveBacklog,
            COALESCE(osm.AvgTurnaroundHours, 0.0) AS AvgTurnaroundHours,
            ROUND(CASE WHEN COALESCE(osm.TotalAssigned, 0) > 0 THEN (COALESCE(osm.TotalCleared, 0) * 100.0 / osm.TotalAssigned) ELSE 0.0 END, 1) AS ClearanceRatePct
        FROM VerificationOfficer off
        JOIN VerificationOffice vof ON off.OfficeID = vof.OfficeID
        LEFT JOIN OfficerStageMetrics osm ON off.OfficerID = osm.OfficerID
        WHERE off.AccountStatus = 'ACTIVE'
        ORDER BY ActiveBacklog DESC, TotalCleared DESC
    """)
    officer_workload = [dict(r) for r in cur.fetchall()]

    # 4. Full Applications + Dossiers
    cur.execute("""
        SELECT
            a.ApplicationID, a.ApplicantID, a.OfficeID, a.ApplicationType, a.SubmissionTimestamp,
            a.CurrentStage, a.OverallStatus, a.Priority,
            c.NationalIdentityNo, c.FirstName, c.LastName, c.DateOfBirth, c.Gender,
            c.PrimaryEmail, c.PrimaryPhone, c.CurrentAddressLine, c.City, c.StateProvince, c.PostalCode, c.CountryCode,
            vo.OfficeName, vo.OfficeCode, vo.OfficeAddress, vo.JurisdictionZone,
            i.IssuanceID, i.PassportNumber, i.BookletType, i.IssueDate, i.ExpiryDate, i.MRZCode, i.DispatchTrackingNo, i.DeliveryStatus
        FROM Application a
        JOIN Applicant c ON a.ApplicantID = c.ApplicantID
        JOIN VerificationOffice vo ON a.OfficeID = vo.OfficeID
        LEFT JOIN IssuanceRecord i ON a.ApplicationID = i.ApplicationID
        ORDER BY a.SubmissionTimestamp DESC
    """)
    app_rows = [dict(r) for r in cur.fetchall()]

    applications = []
    dossiers = {}

    for r in app_rows:
        app_id = r["ApplicationID"]
        cit_id = r["ApplicantID"]

        raw_aadhaar = str(r.get("NationalIdentityNo", ""))
        r["MaskedNationalIdentityNo"] = f"XXXX-XXXX-{raw_aadhaar[-4:]}" if len(raw_aadhaar) >= 4 else raw_aadhaar
        raw_phone = str(r.get("PrimaryPhone", ""))
        r["MaskedPrimaryPhone"] = f"{raw_phone[:7]}XX{raw_phone[-3:]}" if len(raw_phone) >= 10 else raw_phone

        cur.execute("""
            SELECT AddressHistoryID, StreetAddress, City, StateProvince, PostalCode, ResidedFrom, ResidedTo
            FROM ApplicantPreviousAddress WHERE ApplicantID = ? ORDER BY ResidedFrom DESC
        """, (cit_id,))
        prev_addresses = [dict(x) for x in cur.fetchall()]

        cur.execute("""
            SELECT ReferenceID, FullName, Relationship, ContactPhone, Email
            FROM ApplicantFamilyReference WHERE ApplicantID = ?
        """, (cit_id,))
        family_refs = [dict(x) for x in cur.fetchall()]

        cur.execute("""
            SELECT
                d.DocumentID, d.DocCategory, d.StorageURI, d.FileHashSHA256, d.FileSize,
                d.MimeType, d.UploadTimestamp, d.VerificationStatus,
                b.CertificateNumber, b.IssuingAuthority, b.PlaceOfBirth, b.RegistrationDate,
                addr.ProofCategory, addr.AddressLine1 AS ProofAddressLine, addr.City AS ProofCity, addr.PostalCode AS ProofPostal, addr.ValidityPeriodMonths,
                idp.IDType, idp.DocumentNumber, idp.IssuingCountry, idp.ExpiryDate AS IDExpiryDate
            FROM Document d
            LEFT JOIN BirthCertificateDoc b ON d.DocumentID = b.DocumentID
            LEFT JOIN AddressProofDoc addr ON d.DocumentID = addr.DocumentID
            LEFT JOIN IdentityProofDoc idp ON d.DocumentID = idp.DocumentID
            WHERE d.ApplicationID = ?
        """, (app_id,))
        documents = [dict(x) for x in cur.fetchall()]

        cur.execute("""
            SELECT
                va.AssignmentID, va.StageName, va.AssignedTimestamp, va.CompletedTimestamp,
                va.StageStatus, va.DecisionRemarks, va.DigitalSignatureHash,
                vo.BadgeNumber, vo.OfficerName, vo.OfficerRole,
                ROUND((julianday(va.CompletedTimestamp) - julianday(va.AssignedTimestamp)) * 24.0, 2) AS DurationHours
            FROM VerificationAssignment va
            JOIN VerificationOfficer vo ON va.OfficerID = vo.OfficerID
            WHERE va.ApplicationID = ? ORDER BY va.AssignedTimestamp ASC
        """, (app_id,))
        stages = [dict(x) for x in cur.fetchall()]

        issuance = None
        if r.get("PassportNumber"):
            issuance = {
                "IssuanceID": r["IssuanceID"],
                "PassportNumber": r["PassportNumber"],
                "BookletType": r["BookletType"],
                "IssueDate": r["IssueDate"],
                "ExpiryDate": r["ExpiryDate"],
                "MRZCode": r["MRZCode"],
                "DispatchTrackingNo": r["DispatchTrackingNo"],
                "DeliveryStatus": r["DeliveryStatus"],
            }

        applications.append({
            "ApplicationID": app_id,
            "ApplicantID": cit_id,
            "ApplicantName": f"{r['FirstName']} {r['LastName']}",
            "PrimaryEmail": r["PrimaryEmail"],
            "PrimaryPhone": r["PrimaryPhone"],
            "Locality": f"{r['City']} ({r['PostalCode']})",
            "CurrentAddressLine": r["CurrentAddressLine"],
            "PostalCode": r["PostalCode"],
            "OfficeName": r["OfficeName"],
            "ApplicationType": r["ApplicationType"],
            "SubmissionTimestamp": r["SubmissionTimestamp"],
            "CurrentStage": r["CurrentStage"],
            "OverallStatus": r["OverallStatus"],
            "Priority": r["Priority"],
            "PassportNumber": r["PassportNumber"],
            "DeliveryStatus": r["DeliveryStatus"],
            "TotalDocs": len(documents),
            "VerifiedDocs": sum(1 for d in documents if d["VerificationStatus"] == "VALID"),
            "FlaggedDocs": sum(1 for d in documents if d["VerificationStatus"] in ("SUSPECT_FRAUD", "REJECTED")),
            "AssignedOfficer": stages[-1]["OfficerName"] if stages else None,
        })

        dossiers[app_id] = {
            "application": r,
            "previousAddresses": prev_addresses,
            "familyReferences": family_refs,
            "documents": documents,
            "stages": stages,
            "issuance": issuance,
        }

    conn.close()
    os.makedirs("static", exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump({
            "stats": stats,
            "stageAnalytics": stage_analytics,
            "officerWorkload": officer_workload,
            "applications": applications,
            "dossiers": dossiers,
        }, f, separators=(",", ":"))

    size_kb = os.path.getsize(OUT_PATH) / 1024.0
    print(f"Exported {len(applications)} Chennai applications to {OUT_PATH} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    export_snapshot()
