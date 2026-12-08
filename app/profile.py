"""Private, owner-only profile editing and protected profile-photo delivery."""
import os
import re
import uuid
import secrets
from datetime import date
from pathlib import Path

import mysql.connector
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required, logout_user
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from .db import get_db

profile_bp = Blueprint("profile", __name__)
PHONE_RE = re.compile(r"^\+8801[3-9]\d{8}$")
GENDERS = {"", "woman", "man", "non_binary", "prefer_not_to_say"}
BLOOD_GROUPS = {"", "A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"}

def normalize_bd_phone(raw):
    value = re.sub(r"[\s()-]", "", (raw or "").strip())
    if value.startswith("00880"):
        value = "+880" + value[5:]
    elif value.startswith("8801"):
        value = "+" + value
    elif value.startswith("01") and len(value) == 11:
        value = "+88" + value
    if value and not PHONE_RE.fullmatch(value):
        raise ValueError("Enter a valid Bangladesh mobile number, e.g. 01XXXXXXXXX.")
    return value or None

def _photo_extension(upload):
    header = upload.stream.read(16)
    upload.stream.seek(0)
    if header.startswith(b"\xff\xd8\xff"): return ".jpg"
    if header.startswith(b"\x89PNG\r\n\x1a\n"): return ".png"
    if header.startswith(b"RIFF") and header[8:12] == b"WEBP": return ".webp"
    raise ValueError("Profile photo must be a valid JPG, PNG or WEBP image.")

def _saved_locations():
    cursor=get_db().cursor(dictionary=True)
    try:
        cursor.execute("""SELECT s.saved_location_id,s.location_id,s.category,s.custom_name,
            COALESCE(s.custom_name,CASE s.category WHEN 'home' THEN 'Home' WHEN 'university' THEN 'University' WHEN 'office' THEN 'Office' END) AS saved_as,
            COALESCE(l.display_name,l.city) AS label,l.latitude,l.longitude
            FROM saved_locations s JOIN locations l ON l.location_id=s.location_id
            WHERE s.user_id=%s ORDER BY FIELD(s.category,'home','university','office','custom'),s.custom_name""",(current_user.user_id,))
        return cursor.fetchall()
    finally:
        cursor.close()

def _profile_row():
    cursor = get_db().cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM user_profiles WHERE user_id=%s", (current_user.user_id,))
        return cursor.fetchone() or {}
    finally:
        cursor.close()

@profile_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        full_name = " ".join(request.form.get("full_name", current_user.full_name).split())
        if not 2 <= len(full_name) <= 100:
            flash("Full name must be between 2 and 100 characters.", "error")
            return render_template("profile.html", profile=_profile_row(), saved_locations=_saved_locations()), 400
        limits = {"present_address":255,"permanent_address":255,"institution":160,"department":120,
                  "student_id":80,"occupation":120,"emergency_contact_name":100,
                  "emergency_contact_relationship":60,"bio":500}
        values = {k:(" ".join(request.form.get(k,"").split()) or None) for k in limits}
        for key, maximum in limits.items():
            if values[key] and len(values[key]) > maximum:
                flash(f"{key.replace('_',' ').title()} must be at most {maximum} characters.","error")
                return render_template("profile.html", profile=_profile_row(), saved_locations=_saved_locations()), 400
        try:
            phone = normalize_bd_phone(request.form.get("phone",""))
            emergency_phone = normalize_bd_phone(request.form.get("emergency_contact_phone",""))
            gender = request.form.get("gender","").strip()
            blood = request.form.get("blood_group","").strip().upper()
            dob_raw = request.form.get("date_of_birth","").strip()
            dob = date.fromisoformat(dob_raw) if dob_raw else None
            batch_raw = request.form.get("batch_year","").strip()
            batch = int(batch_raw) if batch_raw else None
            if gender not in GENDERS: raise ValueError("Choose a valid gender option.")
            if blood not in BLOOD_GROUPS: raise ValueError("Choose a valid blood group.")
            if dob and dob >= date.today(): raise ValueError("Date of birth must be in the past.")
            if batch is not None and not 1950 <= batch <= date.today().year + 8:
                raise ValueError("Enter a valid batch or graduation year.")
            old_photo_path = _profile_row().get("profile_photo_path")
            photo = request.files.get("profile_photo")
            photo_path = None
            if photo and photo.filename:
                ext = _photo_extension(photo)
                photo.stream.seek(0, os.SEEK_END); size = photo.stream.tell(); photo.stream.seek(0)
                if size > 2*1024*1024: raise ValueError("Profile photo must be 2 MB or smaller.")
                directory = Path(current_app.instance_path) / "private_uploads" / "profile_photos"
                directory.mkdir(parents=True, exist_ok=True, mode=0o700)
                directory.chmod(0o700)
                photo_path = uuid.uuid4().hex + ext
                photo.save(directory / photo_path)
                (directory / photo_path).chmod(0o600)
        except (ValueError, OverflowError) as exc:
            flash(str(exc),"error")
            return render_template("profile.html", profile=_profile_row(), saved_locations=_saved_locations()), 400

        connection=get_db(); cursor=connection.cursor()
        try:
            cursor.execute("UPDATE users SET full_name=%s WHERE user_id=%s", (full_name, current_user.user_id))
            cursor.execute("""
              INSERT INTO user_profiles
                (user_id,phone,date_of_birth,gender,present_address,permanent_address,institution,department,
                 student_id,batch_year,occupation,blood_group,emergency_contact_name,emergency_contact_phone,
                 emergency_contact_relationship,bio,profile_photo_path)
              VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
              ON DUPLICATE KEY UPDATE
                phone=VALUES(phone),date_of_birth=VALUES(date_of_birth),gender=VALUES(gender),
                present_address=VALUES(present_address),permanent_address=VALUES(permanent_address),
                institution=VALUES(institution),department=VALUES(department),student_id=VALUES(student_id),
                batch_year=VALUES(batch_year),occupation=VALUES(occupation),blood_group=VALUES(blood_group),
                emergency_contact_name=VALUES(emergency_contact_name),
                emergency_contact_phone=VALUES(emergency_contact_phone),
                emergency_contact_relationship=VALUES(emergency_contact_relationship),bio=VALUES(bio),
                profile_photo_path=COALESCE(VALUES(profile_photo_path),profile_photo_path)
            """,(current_user.user_id,phone,dob,gender or None,values["present_address"],values["permanent_address"],
                 values["institution"],values["department"],values["student_id"],batch,values["occupation"],
                 blood or None,values["emergency_contact_name"],emergency_phone,
                 values["emergency_contact_relationship"],values["bio"],photo_path))
            connection.commit()
        except mysql.connector.Error as exc:
            connection.rollback()
            if photo_path:
                (Path(current_app.instance_path) / "private_uploads" / "profile_photos" / photo_path).unlink(missing_ok=True)
            current_app.logger.warning("Private profile save failed: %s",type(exc).__name__)
            flash("Your profile could not be saved. Please try again.","error")
            return render_template("profile.html",profile=_profile_row(),saved_locations=_saved_locations()),503
        finally:
            cursor.close()
        if photo_path and old_photo_path and old_photo_path != photo_path:
            (Path(current_app.instance_path) / "private_uploads" / "profile_photos" / old_photo_path).unlink(missing_ok=True)
        current_user.full_name = full_name
        flash("Your private profile details were saved.","success")
        return redirect(url_for("profile.profile"))
    return render_template("profile.html",profile=_profile_row(),saved_locations=_saved_locations())

@profile_bp.get("/profile/photo")
@login_required
def profile_photo():
    filename=_profile_row().get("profile_photo_path")
    if not filename or secure_filename(filename)!=filename: abort(404)
    path=Path(current_app.instance_path)/"private_uploads"/"profile_photos"/filename
    if not path.is_file(): abort(404)
    mime={".jpg":"image/jpeg",".png":"image/png",".webp":"image/webp"}.get(path.suffix,"application/octet-stream")
    response = send_file(path,mimetype=mime)
    response.headers["Cache-Control"] = "private, no-store"
    return response


@profile_bp.post("/profile/delete")
@login_required
def delete_profile():
    """Remove private data and anonymise the account while retaining historical FK integrity."""
    if request.form.get("confirmation", "").strip() != "DELETE":
        flash("Type DELETE exactly to confirm profile deletion.", "error")
        return redirect(url_for("profile.profile"))

    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    photo_path = None
    try:
        connection.rollback()
        connection.start_transaction()
        cursor.execute(
            "SELECT password_hash FROM users WHERE user_id=%s AND account_status='active' FOR UPDATE",
            (current_user.user_id,),
        )
        account = cursor.fetchone()
        if not account or not check_password_hash(account["password_hash"], request.form.get("password", "")):
            connection.rollback()
            flash("Your password is incorrect. No changes were made.", "error")
            return redirect(url_for("profile.profile"))
        cursor.execute("SELECT profile_photo_path FROM user_profiles WHERE user_id=%s FOR UPDATE", (current_user.user_id,))
        profile_row = cursor.fetchone()
        photo_path = profile_row.get("profile_photo_path") if profile_row else None
        cursor.execute(
            "UPDATE users SET full_name='Deleted Profile', email=%s, password_hash=%s, account_status='closed' WHERE user_id=%s",
            (f"deleted+{current_user.user_id}@deleted.invalid",
             generate_password_hash(secrets.token_urlsafe(48), method="scrypt"), current_user.user_id),
        )
        cursor.execute("DELETE FROM user_profiles WHERE user_id=%s", (current_user.user_id,))
        cursor.execute("DELETE FROM travel_preferences WHERE user_id=%s", (current_user.user_id,))
        cursor.execute("DELETE FROM user_blocks WHERE blocker_user_id=%s OR blocked_user_id=%s",
                       (current_user.user_id, current_user.user_id))
        cursor.execute(
            "UPDATE trips SET trip_status='cancelled' WHERE owner_user_id=%s AND trip_status IN ('open','full')",
            (current_user.user_id,),
        )
        cursor.execute(
            "UPDATE connection_requests SET request_status='cancelled', responded_at=CURRENT_TIMESTAMP "
            "WHERE request_status='pending' AND (requester_user_id=%s OR trip_id IN "
            "(SELECT trip_id FROM trips WHERE owner_user_id=%s))",
            (current_user.user_id, current_user.user_id),
        )
        cursor.execute("UPDATE trip_participants SET participant_status='withdrawn',withdrawn_at=CURRENT_TIMESTAMP WHERE user_id=%s AND participant_role='passenger' AND trip_id IN (SELECT trip_id FROM trips WHERE trip_status IN ('open','full'))", (current_user.user_id,))
        cursor.execute("UPDATE trips t JOIN connection_requests cr ON cr.trip_id=t.trip_id SET t.seats_available=t.seats_available+1,t.trip_status='open' WHERE cr.requester_user_id=%s AND cr.request_status='accepted' AND t.trip_status IN ('open','full') AND t.departure_at>CURRENT_TIMESTAMP AND t.seats_available<20", (current_user.user_id,))
        cursor.execute("UPDATE connection_requests SET request_status='cancelled',responded_at=CURRENT_TIMESTAMP WHERE requester_user_id=%s AND request_status='accepted' AND trip_id IN (SELECT trip_id FROM trips WHERE trip_status IN ('open','full'))", (current_user.user_id,))
        cursor.execute("UPDATE connection_requests SET message=NULL WHERE requester_user_id=%s", (current_user.user_id,))
        cursor.execute("DELETE FROM saved_locations WHERE user_id=%s", (current_user.user_id,))
        cursor.execute("DELETE FROM user_trip_history WHERE user_id=%s", (current_user.user_id,))
        connection.commit()
    except mysql.connector.Error as exc:
        connection.rollback()
        current_app.logger.warning("Account anonymization failed: %s", type(exc).__name__)
        flash("Your profile could not be deleted right now. Please try again.", "error")
        return redirect(url_for("profile.profile"))
    finally:
        cursor.close()

    if photo_path:
        (Path(current_app.instance_path) / "private_uploads" / "profile_photos" / photo_path).unlink(missing_ok=True)
    logout_user()
    from flask import session
    session.clear()
    flash("Your profile was deleted. Historical trip records now show Deleted Profile.", "success")
    return redirect(url_for("auth.login"))
