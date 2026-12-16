import mysql.connector
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from .db import get_db

blocks_bp = Blueprint("blocks", __name__, url_prefix="/blocks")


def _redirect_after_action(target_user_id):
    raw_trip_id = request.form.get("trip_id", "").strip()
    if raw_trip_id:
        try:
            trip_id = int(raw_trip_id)
        except ValueError:
            trip_id = 0
        if trip_id > 0:
            cursor = get_db().cursor()
            try:
                cursor.execute(
                    "SELECT 1 FROM trips WHERE trip_id = %s AND owner_user_id = %s",
                    (trip_id, target_user_id),
                )
                if cursor.fetchone():
                    return redirect(url_for("trips.trip_detail", trip_id=trip_id))
            finally:
                cursor.close()
    return redirect(url_for("blocks.list_blocks"))


@blocks_bp.get("")
@login_required
def list_blocks():
    cursor = get_db().cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT b.blocked_user_id, u.full_name, b.reason, b.created_at
            FROM user_blocks AS b
            JOIN users AS u ON u.user_id = b.blocked_user_id
            WHERE b.blocker_user_id = %s
            ORDER BY b.created_at DESC, b.block_id DESC
            """,
            (current_user.user_id,),
        )
        blocked_users = cursor.fetchall()
    finally:
        cursor.close()
    return render_template("blocks/list.html", blocked_users=blocked_users)


@blocks_bp.post("/<int:user_id>/block")
@login_required
def block_user(user_id):
    if user_id == current_user.user_id:
        abort(404)
    reason = request.form.get("reason", "").strip()
    if len(reason) > 255:
        flash("The block note cannot exceed 255 characters.", "error")
        return _redirect_after_action(user_id)

    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        connection.rollback()
        connection.start_transaction()
        cursor.execute(
            "SELECT user_id FROM users WHERE user_id = %s AND account_status = 'active' FOR UPDATE",
            (user_id,),
        )
        if cursor.fetchone() is None:
            connection.rollback()
            abort(404)
        cursor.execute(
            """
            INSERT IGNORE INTO user_blocks (blocker_user_id, blocked_user_id, reason)
            VALUES (%s, %s, %s)
            """,
            (current_user.user_id, user_id, reason or None),
        )
        connection.commit()
    except mysql.connector.Error as exc:
        connection.rollback()
        current_app.logger.warning("User block failed: %s", type(exc).__name__)
        flash("The user could not be blocked. Please try again.", "error")
        return _redirect_after_action(user_id)
    finally:
        cursor.close()

    flash("This user is now blocked. Their trips will not appear in your matches.", "success")
    return _redirect_after_action(user_id)


@blocks_bp.post("/<int:user_id>/unblock")
@login_required
def unblock_user(user_id):
    if user_id == current_user.user_id:
        abort(404)
    connection = get_db()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "DELETE FROM user_blocks WHERE blocker_user_id = %s AND blocked_user_id = %s",
            (current_user.user_id, user_id),
        )
        connection.commit()
    except mysql.connector.Error as exc:
        connection.rollback()
        current_app.logger.warning("User unblock failed: %s", type(exc).__name__)
        flash("The user could not be unblocked. Please try again.", "error")
        return _redirect_after_action(user_id)
    finally:
        cursor.close()

    flash("The user has been unblocked.", "success")
    return _redirect_after_action(user_id)
