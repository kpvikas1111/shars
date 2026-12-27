import os
import threading
import webbrowser
from flask import Flask, jsonify, render_template, request
from routes.admin import admin_bp
from routes.public import public_bp
from routes.vault import vault_bp

# --- New backend services from shars-copy (frontend unchanged) ---
from services.admin_modules_sync import (
    append_audit_log,
    get_full_workspace_state,
    publish_ocr_courses,
    run_full_sync_check,
    save_catalog_data,
    save_portal_content,
    save_rbac_settings,
)
from services.permanent_vault_db import (
    add_crm_internal_note,
    create_point_in_time_snapshot,
    decide_staging_batch,
    enqueue_staging_batch,
    export_bulk_csv_matrix,
    get_crm_pipeline_data,
    get_permanent_vault_file_path,
    get_permanent_vault_inspector,
    get_search_conversion_analytics,
    get_snapshot_payload,
    get_staging_and_versioning_data,
    init_permanent_vault,
    parse_and_validate_bulk_csv,
    persist_catalog_into_vault,
    record_analytics_event,
    save_routing_rules,
    schedule_publish_or_archive,
    sync_ticket_into_crm,
    update_crm_lead,
)
from services.tickets_sync import (
    append_ticket_reply,
    cancel_user_ticket,
    create_ticket,
    delete_ticket_admin,
    get_sync_rev,
    init_tickets_db,
    is_valid_mobile,
    list_tickets,
    update_ticket_admin,
)

app = Flask(__name__)
app.register_blueprint(public_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(vault_bp)


@app.route("/admin")
def admin_page():
    return render_template("admin.html")


# =====================================================================
# New backend API routes (portal content, RBAC, CRM, analytics, staging,
# bulk CSV, snapshots, scheduled jobs, vault inspector/download)
# =====================================================================

@app.route("/api/admin/workspace", methods=["GET"])
def api_admin_workspace():
    ws = get_full_workspace_state()
    return jsonify({"ok": True, "workspace": ws})


@app.route("/api/admin/catalog", methods=["POST"])
def api_admin_catalog():
    payload = request.get_json(silent=True) or {}
    ws = save_catalog_data(payload)
    return jsonify({"ok": True, "workspace": ws})


@app.route("/api/admin/ocr-publish", methods=["POST"])
def api_admin_ocr_publish():
    payload = request.get_json(silent=True) or {}
    college_key = payload.get("college_key")
    courses = payload.get("courses") or []
    replace_existing = bool(payload.get("replace_existing"))
    ws = publish_ocr_courses(college_key, courses, replace_existing=replace_existing)
    return jsonify({"ok": True, "workspace": ws})


@app.route("/api/admin/portal-content", methods=["POST"])
def api_admin_portal_content():
    payload = request.get_json(silent=True) or {}
    ws = save_portal_content(payload)
    return jsonify({"ok": True, "workspace": ws})


@app.route("/api/admin/rbac", methods=["POST"])
def api_admin_rbac():
    payload = request.get_json(silent=True) or {}
    ws = save_rbac_settings(payload)
    return jsonify({"ok": True, "workspace": ws})


@app.route("/api/sync/all", methods=["POST"])
def api_sync_all():
    ws = run_full_sync_check()
    return jsonify({"ok": True, "workspace": ws})


# --- Module 8: CRM ---
@app.route("/api/admin/crm", methods=["GET"])
def api_admin_crm():
    crm = get_crm_pipeline_data()
    return jsonify({"ok": True, "crm": crm})


@app.route("/api/admin/crm/update", methods=["POST"])
def api_admin_crm_update():
    payload = request.get_json(silent=True) or {}
    mobile = payload.get("mobile")
    crm = update_crm_lead(mobile, payload)
    return jsonify({"ok": True, "crm": crm})


@app.route("/api/admin/crm/note", methods=["POST"])
def api_admin_crm_note():
    payload = request.get_json(silent=True) or {}
    crm = add_crm_internal_note(
        payload.get("mobile"),
        payload.get("note_text"),
        call_outcome=payload.get("call_outcome", ""),
    )
    return jsonify({"ok": True, "crm": crm})


@app.route("/api/admin/crm/routing", methods=["POST"])
def api_admin_crm_routing():
    payload = request.get_json(silent=True) or {}
    crm = save_routing_rules(payload)
    return jsonify({"ok": True, "crm": crm})


# --- Module 13: Analytics ---
@app.route("/api/admin/analytics", methods=["GET"])
def api_admin_analytics():
    analytics = get_search_conversion_analytics()
    return jsonify({"ok": True, "analytics": analytics})


@app.route("/api/analytics/track", methods=["POST"])
def api_analytics_track():
    payload = request.get_json(silent=True) or {}
    record_analytics_event(payload)
    return jsonify({"ok": True})


# --- Module 14: Staging, Bulk CSV, Snapshots, Scheduled Jobs ---
@app.route("/api/admin/staging", methods=["GET"])
def api_admin_staging():
    staging = get_staging_and_versioning_data()
    return jsonify({"ok": True, "staging": staging})


@app.route("/api/admin/staging/decide", methods=["POST"])
def api_admin_staging_decide():
    payload = request.get_json(silent=True) or {}
    batch_id = payload.get("batch_id")
    approve = bool(payload.get("approve"))
    staging, pub_payload = decide_staging_batch(batch_id, approve=approve)
    if pub_payload:
        publish_ocr_courses(pub_payload["college_key"], pub_payload["courses"])
    return jsonify({"ok": True, "staging": staging})


@app.route("/api/admin/bulk-csv/import", methods=["POST"])
def api_admin_bulk_csv_import():
    payload = request.get_json(silent=True) or {}
    csv_text = payload.get("csv_text") or ""
    by_college, errors = parse_and_validate_bulk_csv(csv_text)
    if errors:
        return jsonify({"ok": False, "error": " | ".join(errors[:3])}), 400
    if not by_college:
        return jsonify({"ok": False, "error": "No valid rows found in CSV."}), 400
    hold_stage = bool(payload.get("hold_in_staging", True))
    for ckey, courses in by_college.items():
        if hold_stage:
            enqueue_staging_batch(f"CSV Import ({ckey})", "CSV Bulk Importer", ckey, courses)
        else:
            publish_ocr_courses(ckey, courses)
    staging = get_staging_and_versioning_data()
    return jsonify({"ok": True, "staging": staging})


@app.route("/api/admin/bulk-csv/export", methods=["GET"])
def api_admin_bulk_csv_export():
    from flask import Response
    csv_out = export_bulk_csv_matrix()
    return Response(
        csv_out,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=vcs-colleges-fees-matrix.csv"},
    )


@app.route("/api/admin/snapshots/create", methods=["POST"])
def api_admin_snapshot_create():
    payload = request.get_json(silent=True) or {}
    ws = get_full_workspace_state()
    state = ws.get("portal_content", {})
    result = create_point_in_time_snapshot(
        payload.get("label"),
        ws.get("catalog", {}),
        {"portal_content": ws.get("portal_content", {}), "rbac": ws.get("rbac", {})},
    )
    return jsonify({"ok": True, "staging": result})


@app.route("/api/admin/snapshots/restore", methods=["POST"])
def api_admin_snapshot_restore():
    payload = request.get_json(silent=True) or {}
    snap = get_snapshot_payload(payload.get("snapshot_id"))
    save_catalog_data(snap["catalog"])
    if isinstance(snap.get("state"), dict) and snap["state"].get("portal_content"):
        save_portal_content(snap["state"]["portal_content"])
    return jsonify({"ok": True, "staging": get_staging_and_versioning_data()})


@app.route("/api/admin/scheduled-jobs", methods=["POST"])
def api_admin_scheduled_jobs():
    payload = request.get_json(silent=True) or {}
    staging = schedule_publish_or_archive(
        payload.get("job_type"),
        payload.get("college_key"),
        payload.get("academic_year"),
        payload.get("execute_at"),
    )
    return jsonify({"ok": True, "staging": staging})


# --- Vault inspector & download ---
@app.route("/api/admin/vault-inspector", methods=["GET", "POST"])
def api_admin_vault_inspector():
    payload = request.get_json(silent=True) or {}
    insp = get_permanent_vault_inspector(
        table_name=payload.get("table") or "clients_crm",
        custom_sql=payload.get("sql") or "",
    )
    return jsonify({"ok": True, "inspector": insp})


@app.route("/api/admin/vault-download", methods=["GET"])
def api_admin_vault_download():
    from flask import send_file
    db_file = get_permanent_vault_file_path()
    return send_file(db_file, as_attachment=True, download_name="vcs_permanent_vault.db")


# =====================================================================
# Security headers (existing)
# =====================================================================

@app.after_request
def add_security_headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "SAMEORIGIN"
    resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return resp


# Initialize new services on import
init_permanent_vault()
init_tickets_db()


if __name__ == "__main__":
    if not os.environ.get("VERCEL"):
        threading.Timer(1.2, lambda: webbrowser.open("http://127.0.0.1:5000")).start()
    app.run(debug=False, port=5000)
