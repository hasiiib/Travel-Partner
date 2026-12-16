"""Private saved places (Home, University, Office and custom labels)."""
import mysql.connector
from flask import Blueprint, current_app, jsonify, request
from flask_login import current_user, login_required

from .db import get_db
from .dhaka_scope import is_dhaka_point
from .extensions import limiter

saved_locations_bp = Blueprint("saved_locations", __name__)


def _row(cursor, saved_id):
    cursor.execute(
        """SELECT s.saved_location_id,s.location_id,s.category,s.custom_name,
                  COALESCE(l.display_name,l.city) AS label,l.latitude,l.longitude
           FROM saved_locations s JOIN locations l ON l.location_id=s.location_id
           WHERE s.saved_location_id=%s AND s.user_id=%s""",
        (saved_id,current_user.user_id),
    )
    return cursor.fetchone()


@saved_locations_bp.get("/api/saved-locations")
@login_required
def list_saved_locations():
    cursor=get_db().cursor(dictionary=True)
    try:
        cursor.execute(
            """SELECT s.saved_location_id,s.location_id,s.category,s.custom_name,
                      COALESCE(s.custom_name,CASE s.category WHEN 'home' THEN 'Home'
                        WHEN 'university' THEN 'University' WHEN 'office' THEN 'Office' END) AS saved_as,
                      COALESCE(l.display_name,l.city) AS label,l.latitude,l.longitude
               FROM saved_locations s JOIN locations l ON l.location_id=s.location_id
               WHERE s.user_id=%s ORDER BY FIELD(s.category,'home','university','office','custom'),s.custom_name""",
            (current_user.user_id,),
        )
        rows=cursor.fetchall()
        for row in rows:
            row["latitude"]=float(row["latitude"])
            row["longitude"]=float(row["longitude"])
        return jsonify({"saved_locations":rows})
    finally:
        cursor.close()


@saved_locations_bp.post("/api/saved-locations")
@login_required
@limiter.limit("12 per minute")
def save_location():
    data=request.get_json(silent=True) or {}
    try:
        location_id=int(data.get("location_id"))
    except (TypeError,ValueError):
        return jsonify({"error":"Choose a location first."}),400
    category=str(data.get("category") or "").strip().lower()
    if category not in {"home","university","office","custom"}:
        return jsonify({"error":"Choose Home, University, Office or Custom."}),400
    custom_name=" ".join(str(data.get("custom_name") or "").split()) or None
    if category=="custom" and (not custom_name or len(custom_name)>60):
        return jsonify({"error":"Enter a custom name between 1 and 60 characters."}),400
    if category!="custom":
        custom_name=None
    connection=get_db();cursor=connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT latitude,longitude FROM locations WHERE location_id=%s",(location_id,))
        place=cursor.fetchone()
        if not place or not is_dhaka_point(place["latitude"],place["longitude"]):
            return jsonify({"error":"Only valid Dhaka locations can be saved."}),400
        if category=="custom":
            cursor.execute("SELECT saved_location_id FROM saved_locations WHERE user_id=%s AND category='custom' AND LOWER(custom_name)=LOWER(%s)",(current_user.user_id,custom_name))
        else:
            cursor.execute("SELECT saved_location_id FROM saved_locations WHERE user_id=%s AND category=%s",(current_user.user_id,category))
        existing=cursor.fetchone()
        if existing:
            cursor.execute("UPDATE saved_locations SET location_id=%s,custom_name=%s WHERE saved_location_id=%s AND user_id=%s",(location_id,custom_name,existing["saved_location_id"],current_user.user_id))
            saved_id=existing["saved_location_id"]
        else:
            cursor.execute("INSERT INTO saved_locations (user_id,location_id,category,custom_name) VALUES (%s,%s,%s,%s)",(current_user.user_id,location_id,category,custom_name))
            saved_id=cursor.lastrowid
        connection.commit()
        return jsonify({"saved_location_id":saved_id,"message":"Saved place updated."}),201
    except mysql.connector.Error as exc:
        connection.rollback()
        current_app.logger.warning("Saved place update failed: %s",type(exc).__name__)
        return jsonify({"error":"Could not save this place right now."}),503
    finally:
        cursor.close()


@saved_locations_bp.post("/api/saved-locations/<int:saved_id>/rename")
@login_required
@limiter.limit("12 per minute")
def rename_saved_location(saved_id):
    data=request.get_json(silent=True) or {}
    name=" ".join(str(data.get("custom_name") or "").split())
    if not 1<=len(name)<=60:
        return jsonify({"error":"Saved name must be 1–60 characters."}),400
    connection=get_db();cursor=connection.cursor()
    try:
        cursor.execute("UPDATE saved_locations SET custom_name=%s WHERE saved_location_id=%s AND user_id=%s AND category='custom'",(name,saved_id,current_user.user_id))
        if cursor.rowcount!=1:
            connection.rollback()
            return jsonify({"error":"Only your custom saved places can be renamed."}),404
        connection.commit()
        return jsonify({"message":"Saved name updated."})
    except mysql.connector.Error as exc:
        connection.rollback()
        current_app.logger.warning("Saved place rename failed: %s",type(exc).__name__)
        return jsonify({"error":"Could not rename this place."}),503
    finally:
        cursor.close()


@saved_locations_bp.post("/api/saved-locations/<int:saved_id>/delete")
@login_required
@limiter.limit("12 per minute")
def delete_saved_location(saved_id):
    connection=get_db();cursor=connection.cursor()
    try:
        cursor.execute("DELETE FROM saved_locations WHERE saved_location_id=%s AND user_id=%s",(saved_id,current_user.user_id))
        if cursor.rowcount!=1:
            connection.rollback()
            return jsonify({"error":"Saved place not found."}),404
        connection.commit()
        return jsonify({"message":"Saved place removed."})
    except mysql.connector.Error as exc:
        connection.rollback()
        current_app.logger.warning("Saved place deletion failed: %s",type(exc).__name__)
        return jsonify({"error":"Could not remove this place right now."}),503
    finally:
        cursor.close()
