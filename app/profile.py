"""Private, owner-only profile editing and protected profile-photo delivery."""
import os
import secrets
import uuid
from pathlib import Path

import mysql.connector
from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from flask_login import current_user, login_required, logout_user
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from .db import get_db
from .extensions import limiter
from .recovery import issue_code, password_problem
from .validators import normalize_bd_phone, normalize_email

profile_bp = Blueprint("profile", __name__)
GENDERS = {"", "woman", "man", "non_binary", "prefer_not_to_say"}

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
        cursor.execute("SELECT p.*, u.recovery_code_created_at FROM users u "
                       "LEFT JOIN user_profiles p ON p.user_id=u.user_id WHERE u.user_id=%s", (current_user.user_id,))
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
        limits = {"institution":160,"occupation":120,"emergency_contact_name":100,
                  "emergency_contact_relationship":60,"bio":500}
        values = {k:(" ".join(request.form.get(k,"").split()) or None) for k in limits}
        for key, maximum in limits.items():
            if values[key] and len(values[key]) > maximum:
                flash(f"{key.replace('_',' ').title()} must be at most {maximum} characters.","error")
                return render_template("profile.html", profile=_profile_row(), saved_locations=_saved_locations()), 400
        try:
            emergency_phone = normalize_bd_phone(request.form.get("emergency_contact_phone",""))
            gender = request.form.get("gender","").strip()
            if gender not in GENDERS: raise ValueError("Choose a valid gender option.")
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
            # Only the fields on the form are written; the login phone is changed
            # through account_settings(). Legacy columns (date of
            # birth, addresses, department, student ID, batch, blood group) are
            # no longer collected and are left untouched rather than wiped.
            cursor.execute("""
              INSERT INTO user_profiles
                (user_id,gender,institution,occupation,emergency_contact_name,
                 emergency_contact_phone,emergency_contact_relationship,bio,share_phone,profile_photo_path)
              VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
              ON DUPLICATE KEY UPDATE
                gender=VALUES(gender),institution=VALUES(institution),
                occupation=VALUES(occupation),emergency_contact_name=VALUES(emergency_contact_name),
                emergency_contact_phone=VALUES(emergency_contact_phone),
                emergency_contact_relationship=VALUES(emergency_contact_relationship),bio=VALUES(bio),share_phone=VALUES(share_phone),
                profile_photo_path=COALESCE(VALUES(profile_photo_path),profile_photo_path)
            """,(current_user.user_id,gender or None,values["institution"],values["occupation"],
                 values["emergency_contact_name"],emergency_phone,
                 values["emergency_contact_relationship"],values["bio"],
                 1 if request.form.get("share_phone") == "1" else 0,photo_path))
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

def _render_profile(status=200):
    return render_template("profile.html", profile=_profile_row(), saved_locations=_saved_locations()), status


@profile_bp.post("/profile/account")
@login_required
@limiter.limit("5 per minute", error_message="Too many account changes. Please wait a minute.")
def account_settings():
    """Change the sign-in email, phone or password after re-checking the current password."""
    form = request.form
    try:
        email = normalize_email(form.get("email"))
        phone = normalize_bd_phone(form.get("phone", ""))
    except ValueError as exc:
        flash(str(exc), "error")
        return _render_profile(400)
    new_password = form.get("new_password", "")
    problem = password_problem(new_password, form.get("confirm_password", "")) if new_password else None
    if not new_password and form.get("confirm_password", ""):
        problem = "The new passwords do not match."
    if problem:
        flash(problem, "error")
        return _render_profile(400)

    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        connection.rollback()
        connection.start_transaction()
        cursor.execute("SELECT password_hash FROM users WHERE user_id=%s AND account_status='active' FOR UPDATE",
                       (current_user.user_id,))
        account = cursor.fetchone()
        if not account or not check_password_hash(account["password_hash"], form.get("current_password", "")):
            connection.rollback()
            flash("Your current password is incorrect. Nothing was changed.", "error")
            return _render_profile(400)
        # Friendly checks first; the unique keys below are the real guarantee.
        cursor.execute("SELECT 1 FROM users WHERE email=%s AND user_id<>%s LIMIT 1", (email, current_user.user_id))
        if cursor.fetchone():
            connection.rollback()
            flash("That email is already used by another account.", "error")
            return _render_profile(409)
        if phone:
            cursor.execute("SELECT 1 FROM user_profiles WHERE phone=%s AND user_id<>%s LIMIT 1", (phone, current_user.user_id))
            if cursor.fetchone():
                connection.rollback()
                flash("That phone number is already used by another account.", "error")
                return _render_profile(409)
        if new_password:
            cursor.execute("UPDATE users SET email=%s, password_hash=%s WHERE user_id=%s",
                           (email, generate_password_hash(new_password, method="scrypt"), current_user.user_id))
        else:
            cursor.execute("UPDATE users SET email=%s WHERE user_id=%s", (email, current_user.user_id))
        cursor.execute("INSERT INTO user_profiles (user_id, phone) VALUES (%s,%s) "
                       "ON DUPLICATE KEY UPDATE phone=VALUES(phone)", (current_user.user_id, phone))
        connection.commit()
    except mysql.connector.IntegrityError:
        connection.rollback()
        flash("That email or phone number is already used by another account.", "error")
        return _render_profile(409)
    except mysql.connector.Error as exc:
        connection.rollback()
        current_app.logger.warning("Account settings save failed: %s", type(exc).__name__)
        flash("Your login details could not be saved. Please try again.", "error")
        return _render_profile(503)
    finally:
        cursor.close()
    current_user.email = email
    flash("Your login details were updated." + (" Use your new password next time you sign in." if new_password else ""), "success")
    return redirect(url_for("profile.profile"))


@profile_bp.post("/profile/recovery-code")
@login_required
@limiter.limit("5 per hour", error_message="Too many recovery code requests. Try again later.")
def regenerate_recovery_code():
    """Replace the recovery code after re-checking the password; the old code stops working."""
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        connection.rollback()
        connection.start_transaction()
        cursor.execute("SELECT password_hash FROM users WHERE user_id=%s AND account_status='active' FOR UPDATE",
                       (current_user.user_id,))
        account = cursor.fetchone()
        if not account or not check_password_hash(account["password_hash"], request.form.get("password", "")):
            connection.rollback()
            flash("Your password is incorrect. Your recovery code was not changed.", "error")
            return redirect(url_for("profile.profile"))
        code = issue_code(cursor, current_user.user_id)
        connection.commit()
    except mysql.connector.Error as exc:
        connection.rollback()
        current_app.logger.warning("Recovery code regeneration failed: %s", type(exc).__name__)
        flash("A new recovery code could not be created. Please try again.", "error")
        return redirect(url_for("profile.profile"))
    finally:
        cursor.close()
    return render_template("auth/recovery_code.html", code=code, email=current_user.email,
                           heading="New recovery code", intro="Your previous recovery code no longer works.",
                           next_url=url_for("profile.profile"), next_label="Back to profile")


@profile_bp.get("/profile/photo")
@login_required
def profile_photo():
    filename=_profile_row().get("profile_photo_path")
    if not filename or secure_filename(filename)!=filename: abort(404)
    path=Path(current_app.instance_path)/"private_uploads"/"profile_photos"/filename
    if not path.is_file(): abort(404)
    mime={".jpg":"image/jpeg",".png":"image/png",".webp":"image/webp"}.get(path.suffix,"application/octet-stream")
    response = send_file(path,mimetype=mime)
    # Versioned URLs (?v=<photo token>) change whenever the photo changes, so
    # the browser may keep them; the bare URL is always revalidated.
    versioned = request.args.get("v") == filename[:12]
    response.headers["Cache-Control"] = "private, max-age=86400" if versioned else "private, no-store"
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
            "UPDATE users SET full_name='Deleted Profile', email=%s, password_hash=%s, account_status='closed', "
            "recovery_code_hash=NULL, recovery_code_created_at=NULL WHERE user_id=%s",
            (f"deleted+{current_user.user_id}@deleted.invalid",
             generate_password_hash(secrets.token_urlsafe(48), method="scrypt"), current_user.user_id),
        )
        cursor.execute("DELETE FROM user_profiles WHERE user_id=%s", (current_user.user_id,))
        cursor.execute("DELETE FROM travel_preferences WHERE user_id=%s", (current_user.user_id,))
        cursor.execute("DELETE FROM user_blocks WHERE blocker_user_id=%s OR blocked_user_id=%s",
                       (current_user.user_id, current_user.user_id))
        # Confirmed passengers on the departing owner's live trips must be
        # released and told, exactly as an explicit owner cancellation does;
        # otherwise they keep an "accepted" seat on a trip that no longer runs.
        cursor.execute(
            "SELECT p.trip_id,p.user_id FROM trip_participants p "
            "JOIN trips t ON t.trip_id=p.trip_id "
            "WHERE t.owner_user_id=%s AND t.trip_status IN ('open','full') "
            "AND p.participant_role='passenger' AND p.participant_status='active' FOR UPDATE",
            (current_user.user_id,),
        )
        stranded_passengers = cursor.fetchall()
        cursor.execute(
            "UPDATE trips SET trip_status='cancelled',seats_available=0,listing_active=0 "
            "WHERE owner_user_id=%s AND trip_status IN ('open','full')",
            (current_user.user_id,),
        )
        for passenger in stranded_passengers:
            cursor.execute(
                "UPDATE connection_requests SET request_status='cancelled',responded_at=CURRENT_TIMESTAMP "
                "WHERE trip_id=%s AND requester_user_id=%s AND request_status='accepted'",
                (passenger["trip_id"], passenger["user_id"]),
            )
            cursor.execute(
                "UPDATE trip_participants SET participant_status='withdrawn',withdrawn_at=CURRENT_TIMESTAMP "
                "WHERE trip_id=%s AND user_id=%s AND participant_status='active'",
                (passenger["trip_id"], passenger["user_id"]),
            )
            cursor.execute(
                "INSERT INTO user_notifications (user_id,trip_id,notification_type,title,message) "
                "VALUES (%s,%s,'trip_cancelled','Trip cancelled',"
                "'The trip owner closed their account, so this trip has been cancelled.')",
                (passenger["user_id"], passenger["trip_id"]),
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
    session.clear()
    flash("Your profile was deleted. Historical trip records now show Deleted Profile.", "success")
    return redirect(url_for("auth.login"))
