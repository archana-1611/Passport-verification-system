#!/usr/bin/env python3
"""
Passport/National ID Issuance and Verification System
Interactive Flask Web Application - Single City Focus (Chennai Metropolitan Region)
DBMS Capstone Project
"""

import sqlite3
import time
import os
import random
import hashlib
import csv
import io
from datetime import datetime, timedelta
from flask import Flask, render_template, jsonify, request
from flask import Flask, render_template, jsonify, request, Response

app = Flask(__name__)
DB_PATH = "passport_system.db"

@app.after_request
def apply_security_headers(response):
    # Defense-in-Depth Government Cybersecurity Headers (OWASP Top 10)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET,PUT,POST,DELETE,OPTIONS"
    return response

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def log_audit_event(officer_id, officer_name, clearance, action_type, record_id, details, ip="127.0.0.1"):
    """
    Logs an immutable security audit event with cryptographic SHA-256 seal.
    Enforces government data protection compliance.
    """
    try:
        conn = get_db()
        cur = conn.cursor()
        audit_id = f"AUD-CHE-{random.randint(100000, 999999)}"
        now_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        raw = f"{audit_id}|{now_ts}|{officer_id}|{action_type}|{record_id}"
        crypto_hash = hashlib.sha256(raw.encode()).hexdigest()
        cur.execute("""
            INSERT INTO GovernmentAuditLog (AuditID, Timestamp, OfficerID, OfficerName, ClearanceLevel, ActionType, RecordAffected, IPAddress, Status, Details, CryptographicHash)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'AUTHORIZED', ?, ?)
        """, (audit_id, now_ts, officer_id, officer_name, clearance, action_type, record_id, ip, details, crypto_hash))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Audit log failure: {e}")

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/stats")
def get_stats():
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM Application")
    total_apps = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM Application WHERE OverallStatus = 'CLEARED' OR CurrentStage = 'ISSUED'")
    issued_apps = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM Application WHERE OverallStatus = 'IN_PROGRESS'")
    in_progress_apps = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM Application WHERE OverallStatus = 'REJECTED'")
    rejected_apps = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM Document")
    total_docs = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM VerificationAssignment")
    total_assignments = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM VerificationOfficer WHERE AccountStatus = 'ACTIVE'")
    active_officers = cursor.fetchone()[0]
    
    conn.close()
    return jsonify({
        "city": "Chennai Metropolitan Region",
        "officeName": "Regional Passport Office (RPO) - Chennai City",
        "totalApplications": total_apps,
        "issuedPassports": issued_apps,
        "inProgress": in_progress_apps,
        "rejected": rejected_apps,
        "totalDocuments": total_docs,
        "stagesLogged": total_assignments,
        "activeOfficers": active_officers
    })

def _build_application_filters(stage, app_type, priority, search):
    """Builds parameterized SQL WHERE clauses for application registry queries."""
    clauses = ["1=1"]
    params = []

    if stage and stage != "ALL":
        clauses.append("a.CurrentStage = ?")
        params.append(stage)

    if app_type and app_type != "ALL":
        clauses.append("a.ApplicationType = ?")
        params.append(app_type)

    if priority and priority != "ALL":
        clauses.append("a.Priority = ?")
        params.append(priority)

    if search:
        clauses.append(
            "(a.ApplicationID LIKE ? OR c.FirstName LIKE ? OR c.LastName LIKE ? "
            "OR (c.FirstName || ' ' || c.LastName) LIKE ? OR i.PassportNumber LIKE ? "
            "OR c.CurrentAddressLine LIKE ? OR c.PostalCode LIKE ?)"
        )
        wild = f"%{search}%"
        params.extend([wild] * 7)

    return " AND ".join(clauses), params

@app.route("/api/applications")
def get_applications():
    stage = request.args.get("stage", "")
    app_type = request.args.get("appType", "ALL")
    priority = request.args.get("priority", "ALL")
    sort_by = request.args.get("sort", "newest")
    search = request.args.get("search", "").strip()
    limit = int(request.args.get("limit", 60))
    
    limit = min(max(int(request.args.get("limit", 60)), 1), 200)
    offset = max(int(request.args.get("offset", 0)), 0)
    paginated = request.args.get("paginated", "0") == "1"

    where_sql, params = _build_application_filters(stage, app_type, priority, search)

    order_map = {
        "newest": "a.SubmissionTimestamp DESC",
        "oldest": "a.SubmissionTimestamp ASC",
        "priority": "CASE WHEN a.Priority = 'HIGH' THEN 0 ELSE 1 END, a.SubmissionTimestamp DESC",
    }
    order_sql = order_map.get(sort_by, "a.SubmissionTimestamp DESC")

    conn = get_db()
    cursor = conn.cursor()
    
    query = """

    query = f"""
        SELECT 
            a.ApplicationID, 
            a.ApplicantID,
            c.FirstName || ' ' || c.LastName AS ApplicantName,
            c.PrimaryEmail,
            c.PrimaryPhone,
            c.City || ' (' || c.PostalCode || ')' AS Locality,
            vo.OfficeName,
            a.ApplicationType,
            a.SubmissionTimestamp,
            a.CurrentStage,
            a.OverallStatus,
            a.Priority,
            i.PassportNumber
            i.PassportNumber,
            i.DeliveryStatus,
            COALESCE((SELECT COUNT(*) FROM Document d WHERE d.ApplicationID = a.ApplicationID), 0) AS TotalDocs,
            COALESCE((SELECT COUNT(*) FROM Document d WHERE d.ApplicationID = a.ApplicationID AND d.VerificationStatus = 'VALID'), 0) AS VerifiedDocs,
            COALESCE((SELECT COUNT(*) FROM Document d WHERE d.ApplicationID = a.ApplicationID AND d.VerificationStatus IN ('SUSPECT_FRAUD', 'REJECTED')), 0) AS FlaggedDocs,
            (
                SELECT o.OfficerName 
                FROM VerificationAssignment va 
                JOIN VerificationOfficer o ON va.OfficerID = o.OfficerID 
                WHERE va.ApplicationID = a.ApplicationID 
                ORDER BY va.AssignedTimestamp DESC LIMIT 1
            ) AS AssignedOfficer
        FROM Application a
        JOIN Applicant c ON a.ApplicantID = c.ApplicantID
        JOIN VerificationOffice vo ON a.OfficeID = vo.OfficeID
        LEFT JOIN IssuanceRecord i ON a.ApplicationID = i.ApplicationID
        WHERE 1=1
        WHERE {where_sql}
        ORDER BY {order_sql}
        LIMIT ? OFFSET ?
    """
    params = []
    
    if stage and stage != "ALL":
        query += " AND a.CurrentStage = ?"
        params.append(stage)
        
    if search:
        query += " AND (a.ApplicationID LIKE ? OR c.FirstName LIKE ? OR c.LastName LIKE ? OR i.PassportNumber LIKE ? OR c.CurrentAddressLine LIKE ?)"
        wild = f"%{search}%"
        params.extend([wild, wild, wild, wild, wild])
        
    query += " ORDER BY a.SubmissionTimestamp DESC LIMIT ?"
    params.append(limit)
    
    cursor.execute(query, params)
    cursor.execute(query, params + [limit, offset])
    rows = [dict(r) for r in cursor.fetchall()]

    if not paginated:
        conn.close()
        return jsonify(rows)

    count_query = f"""
        SELECT COUNT(*)
        FROM Application a
        JOIN Applicant c ON a.ApplicantID = c.ApplicantID
        LEFT JOIN IssuanceRecord i ON a.ApplicationID = i.ApplicationID
        WHERE {where_sql}
    """
    cursor.execute(count_query, params)
    total_count = cursor.fetchone()[0]

    cursor.execute("SELECT CurrentStage, COUNT(*) FROM Application GROUP BY CurrentStage")
    stage_counts = {r[0]: r[1] for r in cursor.fetchall()}
    cursor.execute("SELECT COUNT(*) FROM Application")
    stage_counts["ALL"] = cursor.fetchone()[0]

    conn.close()
    return jsonify(rows)
    return jsonify({
        "items": rows,
        "totalCount": total_count,
        "stageCounts": stage_counts,
        "limit": limit,
        "offset": offset,
    })

@app.route("/api/applications/export")
def export_applications_csv():
    """Exports filtered Chennai RPO applications as a downloadable CSV report."""
    stage = request.args.get("stage", "ALL")
    app_type = request.args.get("appType", "ALL")
    priority = request.args.get("priority", "ALL")
    search = request.args.get("search", "").strip()

    where_sql, params = _build_application_filters(stage, app_type, priority, search)
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(f"""
        SELECT 
            a.ApplicationID,
            c.FirstName || ' ' || c.LastName AS CitizenName,
            c.PostalCode,
            a.ApplicationType,
            a.Priority,
            a.SubmissionTimestamp,
            a.CurrentStage,
            a.OverallStatus,
            COALESCE(i.PassportNumber, '') AS PassportNumber,
            COALESCE(i.DeliveryStatus, '') AS DeliveryStatus
        FROM Application a
        JOIN Applicant c ON a.ApplicantID = c.ApplicantID
        LEFT JOIN IssuanceRecord i ON a.ApplicationID = i.ApplicationID
        WHERE {where_sql}
        ORDER BY a.SubmissionTimestamp DESC
    """, params)
    rows = cursor.fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "ApplicationID", "CitizenName", "PostalCode", "ApplicationType",
        "Priority", "SubmissionTimestamp", "CurrentStage", "OverallStatus",
        "PassportNumber", "DeliveryStatus"
    ])
    for r in rows:
        writer.writerow(list(r))

    log_audit_event("OFFICER-401", "Dr. M. Balasubramanian", 4, "REGISTRY_EXPORT_CSV", f"FILTER:{stage}", f"Exported {len(rows)} application records as CSV")

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=chennai_rpo_applications.csv"}
    )

@app.route("/api/applications/<app_id>")
def get_application_detail(app_id):
    conn = get_db()
    cursor = conn.cursor()
    
    # 1. Main Application & Citizen info
    cursor.execute("""
        SELECT 
            a.ApplicationID, a.ApplicantID, a.OfficeID, a.ApplicationType, a.SubmissionTimestamp,
            a.CurrentStage, a.OverallStatus, a.Priority,
            c.NationalIdentityNo, c.FirstName, c.LastName, c.DateOfBirth, c.Gender,
            c.PrimaryEmail, c.PrimaryPhone, c.CurrentAddressLine, c.City, c.StateProvince, c.PostalCode, c.CountryCode,
            vo.OfficeName, vo.OfficeCode, vo.OfficeAddress, vo.JurisdictionZone
        FROM Application a
        JOIN Applicant c ON a.ApplicantID = c.ApplicantID
        JOIN VerificationOffice vo ON a.OfficeID = vo.OfficeID
        WHERE a.ApplicationID = ?
    """, (app_id,))
    app_row = cursor.fetchone()
    
    if not app_row:
        conn.close()
        return jsonify({"error": "Application not found"}), 404
        
    app_data = dict(app_row)
    cit_id = app_data["ApplicantID"]
    
    # PII Privacy Masking (Government Compliance: Section 43A IT Act & DPDP Act)
    raw_aadhaar = str(app_data.get("NationalIdentityNo", ""))
    app_data["MaskedNationalIdentityNo"] = f"XXXX-XXXX-{raw_aadhaar[-4:]}" if len(raw_aadhaar) >= 4 else raw_aadhaar
    raw_phone = str(app_data.get("PrimaryPhone", ""))
    app_data["MaskedPrimaryPhone"] = f"{raw_phone[:7]}XX{raw_phone[-3:]}" if len(raw_phone) >= 10 else raw_phone
    
    # Log Security Audit Event
    log_audit_event("OFFICER-401", "Dr. M. Balasubramanian", 4, "DOSSIER_VIEW", app_id, f"Verified citizen identity record for {app_data['FirstName']} {app_data['LastName']}")
    
    # 2. 4NF Decomposed: Previous Addresses in Chennai
    cursor.execute("""
        SELECT AddressHistoryID, StreetAddress, City, StateProvince, PostalCode, ResidedFrom, ResidedTo
        FROM ApplicantPreviousAddress
        WHERE ApplicantID = ?
        ORDER BY ResidedFrom DESC
    """, (cit_id,))
    prev_addresses = [dict(r) for r in cursor.fetchall()]
    
    # 3. 4NF Decomposed: Family References
    cursor.execute("""
        SELECT ReferenceID, FullName, Relationship, ContactPhone, Email
        FROM ApplicantFamilyReference
        WHERE ApplicantID = ?
    """, (cit_id,))
    family_refs = [dict(r) for r in cursor.fetchall()]
    
    # 4. Weak Entity Documents & Specialized Subclasses
    cursor.execute("""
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
    documents = [dict(r) for r in cursor.fetchall()]
    
    # 5. Verification Stage History
    cursor.execute("""
        SELECT 
            va.AssignmentID, va.StageName, va.AssignedTimestamp, va.CompletedTimestamp,
            va.StageStatus, va.DecisionRemarks, va.DigitalSignatureHash,
            vo.BadgeNumber, vo.OfficerName, vo.OfficerRole,
            ROUND((julianday(va.CompletedTimestamp) - julianday(va.AssignedTimestamp)) * 24.0, 2) AS DurationHours
        FROM VerificationAssignment va
        JOIN VerificationOfficer vo ON va.OfficerID = vo.OfficerID
        WHERE va.ApplicationID = ?
        ORDER BY va.AssignedTimestamp ASC
    """, (app_id,))
    stages = [dict(r) for r in cursor.fetchall()]
    
    # 6. Issuance Record (if cleared)
    cursor.execute("""
        SELECT IssuanceID, PassportNumber, BookletType, IssueDate, ExpiryDate, MRZCode, DispatchTrackingNo, DeliveryStatus
        FROM IssuanceRecord
        WHERE ApplicationID = ?
    """, (app_id,))
    issuance_row = cursor.fetchone()
    issuance = dict(issuance_row) if issuance_row else None
    
    conn.close()
    return jsonify({
        "application": app_data,
        "previousAddresses": prev_addresses,
        "familyReferences": family_refs,
        "documents": documents,
        "stages": stages,
        "issuance": issuance
    })

@app.route("/api/applications/<app_id>/advance", methods=["POST"])
def advance_application_stage(app_id):
    """
    Advances an application to the next verification stage or clears it for issuance.
    Enforces BCNF certified officer assignment and strict transactional workflow.
    """
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT ApplicationID, ApplicantID, CurrentStage, OverallStatus FROM Application WHERE ApplicationID = ?", (app_id,))
    app_row = cursor.fetchone()
    if not app_row:
        conn.close()
        return jsonify({"error": "Application not found"}), 404
        
    current_stage = app_row["CurrentStage"]
    overall_status = app_row["OverallStatus"]
    applicant_id = app_row["ApplicantID"]
    
    if current_stage == "ISSUED" or overall_status == "REJECTED":
        conn.close()
        return jsonify({"error": f"Cannot advance application with status {current_stage} / {overall_status}"}), 400

    stage_progression = ['DOCUMENT_VERIFICATION', 'POLICE_VERIFICATION', 'BIOMETRICS', 'FINAL_APPROVAL']
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    body = request.get_json(silent=True) or {}
    remarks = (body.get("remarks") or "").strip() or "Stage cleared by authorized officer at Chennai RPO counter."
    
    # Complete current in-progress assignment
    cursor.execute("""
        UPDATE VerificationAssignment 
        SET StageStatus = 'CLEARED',
            CompletedTimestamp = ?,
            DecisionRemarks = 'Stage cleared by authorized officer at Chennai RPO counter.',
            DecisionRemarks = ?,
            DigitalSignatureHash = ?
        WHERE ApplicationID = ? AND StageStatus IN ('ASSIGNED', 'IN_PROGRESS')
    """, (now_str, f"sig-manual-{random.randint(10000, 99999)}", app_id))
    """, (now_str, remarks, f"sig-manual-{random.randint(10000, 99999)}", app_id))
    
    # Determine Next Stage
    next_stage = None
    if current_stage in stage_progression:
        curr_idx = stage_progression.index(current_stage)
        if curr_idx < len(stage_progression) - 1:
            next_stage = stage_progression[curr_idx + 1]
        else:
            next_stage = "ISSUED"
    else: # SUBMITTED
        next_stage = 'DOCUMENT_VERIFICATION'

    if next_stage == "ISSUED":
        # Final Approval Completed -> Issue Passport
        cursor.execute("UPDATE Application SET CurrentStage = 'ISSUED', OverallStatus = 'CLEARED' WHERE ApplicationID = ?", (app_id,))
        
        # Check citizen name for MRZ
        cursor.execute("SELECT FirstName, DateOfBirth FROM Applicant WHERE ApplicantID = ?", (applicant_id,))
        cit = cursor.fetchone()
        first_name = cit["FirstName"].upper()
        dob_digits = cit["DateOfBirth"].replace("-", "")[2:]
        
        issue_date = datetime.now().strftime("%Y-%m-%d")
        expiry_date = (datetime.now() + timedelta(days=3650)).strftime("%Y-%m-%d")
        pass_num = f"Z{random.randint(1000000, 9999999)}A"
        mrz = f"P<INDPASSPORT<<{first_name}<<<<<<{pass_num}6IND{dob_digits}"
        tracking = f"IN-POST-CHE-{random.randint(100000, 999999)}"
        issuance_id = f"ISSUE-CHE-LIVE-{random.randint(1000, 9999)}"
        
        cursor.execute("""
            INSERT OR REPLACE INTO IssuanceRecord (IssuanceID, ApplicationID, PassportNumber, BookletType, IssueDate, ExpiryDate, MRZCode, DispatchTrackingNo, DeliveryStatus)
            VALUES (?, ?, ?, '36_PAGES', ?, ?, ?, ?, 'PRINTED')
        """, (issuance_id, app_id, pass_num, issue_date, expiry_date, mrz, tracking))
        
        conn.commit()
        conn.close()
        
        log_audit_event("OFFICER-401", "Dr. M. Balasubramanian", 4, "PASSPORT_ISSUED", app_id, f"Granted sovereign passport booklet {pass_num} with MRZ seal.")
        return jsonify({"success": True, "message": "All verification stages cleared! Passport issued successfully.", "nextStage": "ISSUED", "passportNumber": pass_num})
    else:
        # Assign next certified officer (BCNF)
        cursor.execute("""
            SELECT o.OfficerID 
            FROM VerificationOfficer o
            JOIN OfficerStageCertification c ON o.OfficerID = c.OfficerID
            WHERE c.CertifiedStage = ? AND o.AccountStatus = 'ACTIVE'
            LIMIT 1
        """, (next_stage,))
        officer_row = cursor.fetchone()
        assigned_officer = officer_row["OfficerID"] if officer_row else "OFFICER-101"
        
        cursor.execute("UPDATE Application SET CurrentStage = ? WHERE ApplicationID = ?", (next_stage, app_id))
        
        new_asn_id = f"ASN-CHE-LIVE-{random.randint(10000, 99999)}"
        cursor.execute("""
            INSERT INTO VerificationAssignment (AssignmentID, ApplicationID, OfficerID, StageName, AssignedTimestamp, StageStatus, DecisionRemarks)
            VALUES (?, ?, ?, ?, ?, 'IN_PROGRESS', 'Queued for Chennai RPO verification.')
        """, (new_asn_id, app_id, assigned_officer, next_stage, now_str))
        
        conn.commit()
        conn.close()
        
        log_audit_event(assigned_officer, "Authorized RPO Officer", 3, "STAGE_TRANSITION", app_id, f"Advanced to {next_stage} desk.")
        return jsonify({"success": True, "message": f"Application advanced to {next_stage}.", "nextStage": next_stage})

@app.route("/api/applications/<app_id>/reject", methods=["POST"])
def reject_or_hold_application(app_id):
    """Places an application on hold (SUSPENDED) or marks it REJECTED with officer remarks."""
    body = request.get_json(silent=True) or {}
    action_status = body.get("status", "REJECTED")
    if action_status not in ("REJECTED", "SUSPENDED"):
        return jsonify({"error": "Invalid status; expected REJECTED or SUSPENDED"}), 400
    remarks = (body.get("remarks") or "").strip() or "Adverse verification finding logged at Chennai RPO."

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT CurrentStage, OverallStatus FROM Application WHERE ApplicationID = ?", (app_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Application not found"}), 404
    if row["CurrentStage"] == "ISSUED":
        conn.close()
        return jsonify({"error": "Cannot reject an already issued passport"}), 400

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    assignment_status = "REJECTED" if action_status == "REJECTED" else "FLAGGED_ADVERSE"
    cursor.execute("""
        UPDATE VerificationAssignment
        SET StageStatus = ?, CompletedTimestamp = ?, DecisionRemarks = ?, DigitalSignatureHash = ?
        WHERE ApplicationID = ? AND StageStatus IN ('ASSIGNED', 'IN_PROGRESS')
    """, (assignment_status, now_str, remarks, f"sig-adv-{random.randint(10000, 99999)}", app_id))

    new_stage = "REJECTED" if action_status == "REJECTED" else row["CurrentStage"]
    cursor.execute("UPDATE Application SET CurrentStage = ?, OverallStatus = ? WHERE ApplicationID = ?", (new_stage, action_status, app_id))
    conn.commit()
    conn.close()

    log_audit_event("OFFICER-401", "Dr. M. Balasubramanian", 4, f"APPLICATION_{action_status}", app_id, remarks)
    return jsonify({"success": True, "message": f"Application marked {action_status}.", "overallStatus": action_status, "currentStage": new_stage})

@app.route("/api/documents/<doc_id>/verify", methods=["POST"])
def verify_document(doc_id):
    """Updates verification status of an attached proof document (VALID, SUSPECT_FRAUD, REJECTED)."""
    body = request.get_json(silent=True) or {}
    new_status = body.get("status", "VALID")
    if new_status not in ("PENDING", "VALID", "SUSPECT_FRAUD", "REJECTED"):
        return jsonify({"error": "Invalid document verification status"}), 400

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT ApplicationID, DocCategory FROM Document WHERE DocumentID = ?", (doc_id,))
    doc_row = cursor.fetchone()
    if not doc_row:
        conn.close()
        return jsonify({"error": "Document not found"}), 404

    cursor.execute("UPDATE Document SET VerificationStatus = ? WHERE DocumentID = ?", (new_status, doc_id))
    conn.commit()
    conn.close()

    log_audit_event("OFFICER-101", "R. Sundaram", 2, "DOCUMENT_VERIFICATION_UPDATE", doc_id, f"{doc_row['DocCategory']} on {doc_row['ApplicationID']} marked {new_status}")
    return jsonify({"success": True, "documentID": doc_id, "verificationStatus": new_status})

@app.route("/api/applications/<app_id>/dispatch", methods=["POST"])
def update_passport_dispatch(app_id):
    """Updates India Post Speed Post delivery tracking stage for an issued passport."""
    body = request.get_json(silent=True) or {}
    delivery_status = body.get("deliveryStatus", "")
    if delivery_status not in ("PRINTED", "DISPATCHED", "IN_TRANSIT", "DELIVERED"):
        return jsonify({"error": "Invalid deliveryStatus"}), 400

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT IssuanceID, PassportNumber FROM IssuanceRecord WHERE ApplicationID = ?", (app_id,))
    issue_row = cursor.fetchone()
    if not issue_row:
        conn.close()
        return jsonify({"error": "Issuance record not found for application"}), 404

    cursor.execute("UPDATE IssuanceRecord SET DeliveryStatus = ? WHERE ApplicationID = ?", (delivery_status, app_id))
    conn.commit()
    conn.close()

    log_audit_event("OFFICER-401", "Dr. M. Balasubramanian", 4, "PASSPORT_DISPATCH_UPDATE", app_id, f"Passport {issue_row['PassportNumber']} logistics updated to {delivery_status}")
    return jsonify({"success": True, "deliveryStatus": delivery_status})

@app.route("/api/applications", methods=["POST"])
def create_application():
    """
    Submits a new passport application for Chennai City.
    Demonstrates transactional insertion across 4NF normalized relations and weak-entity documents.
    """
    data = request.json or {}
    
    first_name = data.get("firstName", "").strip() or "Senthil"
    last_name = data.get("lastName", "").strip() or "Nathan"
    dob = data.get("dob", "1996-05-15")
    gender = data.get("gender", "MALE")
    phone = data.get("phone", "+91-98401-55555")
    email = data.get("email", f"{first_name.lower()}.{last_name.lower()}@example.in")
    address = data.get("currentAddress", "No. 22, 1st Avenue, Anna Nagar")
    locality = data.get("locality", "Anna Nagar")
    pin = data.get("postalCode", "600040")
    app_type = data.get("appType", "FRESH")
    priority = "HIGH" if app_type == "TATKAAL_EXPEDITED" else "NORMAL"
    
    conn = get_db()
    cursor = conn.cursor()
    
    rand_id = random.randint(1000, 9999)
    cit_id = f"CIT-CHE-{rand_id}"
    app_id = f"APP-2026-CHE-{rand_id}"
    aadhaar_num = f"AADHAAR-{random.randint(1000, 9999)}-{random.randint(1000, 9999)}"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # 1. Insert Applicant
    cursor.execute("""
        INSERT INTO Applicant (ApplicantID, NationalIdentityNo, FirstName, LastName, DateOfBirth, Gender, PrimaryEmail, PrimaryPhone, CurrentAddressLine, City, StateProvince, PostalCode, CountryCode)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Chennai', 'Tamil Nadu', ?, 'IND')
    """, (cit_id, aadhaar_num, first_name, last_name, dob, gender, email, phone, f"{address}, {locality}", pin))
    
    # 2. Insert 4NF Previous Addresses (MVD Independence)
    cursor.execute("""
        INSERT INTO ApplicantPreviousAddress (AddressHistoryID, ApplicantID, StreetAddress, City, StateProvince, PostalCode, ResidedFrom, ResidedTo)
        VALUES (?, ?, 'Old No. 44, G.N. Chetty Road, T. Nagar', 'Chennai', 'Tamil Nadu', '600017', '2021-01-01', '2024-06-30')
    """, (f"ADDR-CHE-NEW-{rand_id}", cit_id))
    
    # 3. Insert 4NF Family References
    cursor.execute("""
        INSERT INTO ApplicantFamilyReference (ReferenceID, ApplicantID, FullName, Relationship, ContactPhone, Email)
        VALUES (?, ?, ?, 'Father', '+91-98400-11223', ?)
    """, (f"REF-CHE-NEW-{rand_id}", cit_id, f"K. {last_name}", f"k.{last_name.lower()}@example.in"))
    
    # 4. Insert Application
    cursor.execute("""
        INSERT INTO Application (ApplicationID, ApplicantID, OfficeID, ApplicationType, SubmissionTimestamp, CurrentStage, OverallStatus, Priority)
        VALUES (?, ?, 'OFF-CHE-01', ?, ?, 'DOCUMENT_VERIFICATION', 'IN_PROGRESS', ?)
    """, (app_id, cit_id, app_type, now_str, priority))
    
    # 5. Insert Weak Entity Documents & Specialized Subclasses
    doc_bc = f"DOC-CHE-{rand_id}-BC"
    doc_addr = f"DOC-CHE-{rand_id}-AD"
    doc_id = f"DOC-CHE-{rand_id}-ID"
    
    cursor.execute("""
        INSERT INTO Document (DocumentID, ApplicationID, DocCategory, StorageURI, FileHashSHA256, FileSize, MimeType, UploadTimestamp, VerificationStatus)
        VALUES 
        (?, ?, 'BIRTH_PROOF', ?, ?, 1250000, 'application/pdf', ?, 'PENDING'),
        (?, ?, 'ADDRESS_PROOF', ?, ?, 840000, 'application/pdf', ?, 'PENDING'),
        (?, ?, 'IDENTITY_PROOF', ?, ?, 1950000, 'image/jpeg', ?, 'PENDING')
    """, (
        doc_bc, app_id, f"s3://vault/chennai/2026/{rand_id}/birth_cert.pdf", f"hash_bc_{rand_id}", now_str,
        doc_addr, app_id, f"s3://vault/chennai/2026/{rand_id}/tneb_bill.pdf", f"hash_ad_{rand_id}", now_str,
        doc_id, app_id, f"s3://vault/chennai/2026/{rand_id}/aadhaar_card.jpg", f"hash_id_{rand_id}", now_str
    ))
    
    cursor.execute("""
        INSERT INTO BirthCertificateDoc (DocumentID, CertificateNumber, IssuingAuthority, PlaceOfBirth, RegistrationDate)
        VALUES (?, ?, 'Greater Chennai Corporation', 'Chennai', ?)
    """, (doc_bc, f"BC-TN-CHE-{dob[:4]}-{rand_id}", dob))
    
    cursor.execute("""
        INSERT INTO AddressProofDoc (DocumentID, ProofCategory, AddressLine1, City, PostalCode, ValidityPeriodMonths)
        VALUES (?, 'UTILITY_ELECTRICITY', ?, 'Chennai', ?, 3)
    """, (doc_addr, f"{address}, {locality}", pin))
    
    cursor.execute("""
        INSERT INTO IdentityProofDoc (DocumentID, IDType, DocumentNumber, IssuingCountry, ExpiryDate)
        VALUES (?, 'TAX_PAN', ?, 'IND', '2036-05-15')
    """, (doc_id, f"ABCDE{rand_id}F"))
    
    # 6. Assign Document Scrutiny Officer (BCNF Certified)
    cursor.execute("""
        INSERT INTO VerificationAssignment (AssignmentID, ApplicationID, OfficerID, StageName, AssignedTimestamp, StageStatus, DecisionRemarks)
        VALUES (?, ?, 'OFFICER-101', 'DOCUMENT_VERIFICATION', ?, 'IN_PROGRESS', 'Initial application intake at Chennai RPO counter.')
    """, (f"ASN-CHE-{rand_id}-1", app_id, now_str))
    
    conn.commit()
    conn.close()
    
    # Cryptographic Audit Log
    log_audit_event("OFFICER-101", "R. Sundaram", 2, "APPLICATION_INTAKE", app_id, f"Intake completed for {first_name} {last_name} ({priority}) at Chennai RPO Counter 1")

    return jsonify({
        "success": True,
        "message": "Application created successfully in Chennai RPO database!",
        "applicationID": app_id,
        "applicantID": cit_id,
        "stage": "DOCUMENT_VERIFICATION"
    })

@app.route("/api/audit-logs")
def get_audit_logs():
    """
    Returns the immutable security audit trail for compliance officers and DBAs.
    """
    limit = int(request.args.get("limit", 60))
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT AuditID, Timestamp, OfficerID, OfficerName, ClearanceLevel, ActionType, RecordAffected, IPAddress, Status, Details, CryptographicHash
        FROM GovernmentAuditLog
        ORDER BY Timestamp DESC, AuditID DESC
        LIMIT ?
    """, (limit,))
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify(rows)

@app.route("/api/applications/<app_id>/reveal-pii", methods=["POST"])
def reveal_pii(app_id):
    """
    Authorized decryption of PII (Aadhaar / National ID).
    Strictly recorded in the tamper-evident cryptographic audit log.
    """
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT c.NationalIdentityNo, c.FirstName, c.LastName
        FROM Application a
        JOIN Applicant c ON a.ApplicantID = c.ApplicantID
        WHERE a.ApplicationID = ?
    """, (app_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "Application not found"}), 404
        
    log_audit_event("OFFICER-401", "Dr. M. Balasubramanian", 4, "PII_DECRYPT_UNMASK", app_id, f"Authorized decryption of citizen Aadhaar credential for {row['FirstName']} {row['LastName']}")
    return jsonify({
        "success": True,
        "nationalIdentityNo": row["NationalIdentityNo"]
    })

@app.route("/api/stage-analytics")
def get_stage_analytics():
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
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
        ORDER BY AvgProcessingHours DESC;
    """)
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify(rows)

@app.route("/api/officer-workload")
def get_officer_workload():
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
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
            off.OfficerID,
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
    """)
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify(rows)

@app.route("/api/query-benchmark")
def run_query_benchmark():
    query_type = request.args.get("type", "stage_sla")
    mode = request.args.get("mode", "optimized")
    
    conn = get_db()
    cursor = conn.cursor()
    
    if query_type == "stage_sla":
        if mode == "unoptimized":
            sql = """
            SELECT 
                vo.OfficeName,
                va.StageName,
                COUNT(*) AS TotalCompleted,
                ROUND(AVG((julianday(va.CompletedTimestamp) - julianday(va.AssignedTimestamp)) * 24.0), 2) AS AvgProcessingHours
            FROM VerificationOffice vo
            JOIN Application app ON vo.OfficeID = app.OfficeID
            JOIN VerificationAssignment va ON app.ApplicationID = va.ApplicationID
            WHERE va.StageStatus = 'CLEARED'
              AND va.CompletedTimestamp IS NOT NULL
              AND app.SubmissionTimestamp >= '2026-01-01 00:00:00'
            GROUP BY vo.OfficeName, va.StageName
            ORDER BY AvgProcessingHours DESC;
            """
        else:
            sql = """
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
                ROUND(AVG(ca.DurationHours), 2) AS AvgProcessingHours
            FROM FilteredApps fa
            JOIN ClearedAssignments ca ON fa.ApplicationID = ca.ApplicationID
            JOIN VerificationOffice vo ON fa.OfficeID = vo.OfficeID
            GROUP BY vo.OfficeName, ca.StageName
            ORDER BY AvgProcessingHours DESC;
            """
    else: # officer workload
        if mode == "unoptimized":
            sql = """
            SELECT 
                off.BadgeNumber,
                off.OfficerName,
                off.OfficerRole,
                (SELECT COUNT(*) FROM VerificationAssignment va WHERE va.OfficerID = off.OfficerID) AS TotalAssigned,
                (SELECT COUNT(*) FROM VerificationAssignment va WHERE va.OfficerID = off.OfficerID AND va.StageStatus = 'CLEARED') AS TotalCleared
            FROM VerificationOfficer off
            WHERE off.AccountStatus = 'ACTIVE';
            """
        else:
            sql = """
            WITH OfficerStageMetrics AS (
                SELECT OfficerID, COUNT(*) AS TotalAssigned, COUNT(CASE WHEN StageStatus = 'CLEARED' THEN 1 END) AS TotalCleared
                FROM VerificationAssignment
                GROUP BY OfficerID
            )
            SELECT off.BadgeNumber, off.OfficerName, off.OfficerRole, osm.TotalAssigned, osm.TotalCleared
            FROM VerificationOfficer off
            LEFT JOIN OfficerStageMetrics osm ON off.OfficerID = osm.OfficerID
            WHERE off.AccountStatus = 'ACTIVE';
            """
            
    # Measure Execution Latency
    t0 = time.perf_counter()
    cursor.execute(sql)
    results = [dict(r) for r in cursor.fetchall()]
    t1 = time.perf_counter()
    latency_ms = (t1 - t0) * 1000.0
    
    # Get EXPLAIN QUERY PLAN
    cursor.execute("EXPLAIN QUERY PLAN " + sql)
    plan_steps = [{"step": r[0], "parent": r[1], "detail": r[3]} for r in cursor.fetchall()]
    
    conn.close()
    return jsonify({
        "queryType": query_type,
        "mode": mode,
        "sql": sql.strip(),
        "latencyMs": round(latency_ms, 3),
        "resultCount": len(results),
        "explainPlan": plan_steps
    })

if __name__ == "__main__":
    print("=" * 70)
    print("  PASSPORT & NATIONAL ID VERIFICATION SYSTEM (CHENNAI RPO)")
    print("  Server launching at: http://127.0.0.1:5000")
    print("=" * 70)
    app.run(host="0.0.0.0", port=5000, debug=False)
