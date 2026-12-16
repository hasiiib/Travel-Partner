"""Co-traveller trust signals: star ratings and opt-in phone sharing."""


def rating_summaries(cursor, user_ids):
    """``{user_id: {"avg": 4.5, "count": 3}}`` for users who have been rated."""
    ids = sorted({int(user_id) for user_id in user_ids if user_id is not None})
    if not ids:
        return {}
    marks = ",".join(["%s"] * len(ids))
    cursor.execute(
        f"SELECT rated_user_id, AVG(stars) AS avg_stars, COUNT(*) AS rating_count "
        f"FROM trip_ratings WHERE rated_user_id IN ({marks}) GROUP BY rated_user_id",
        tuple(ids),
    )
    summaries = {}
    for row in cursor.fetchall():
        row = row if isinstance(row, dict) else dict(zip(("rated_user_id", "avg_stars", "rating_count"), row))
        summaries[int(row["rated_user_id"])] = {"avg": round(float(row["avg_stars"]), 1),
                                                "count": int(row["rating_count"])}
    return summaries


def co_travellers(cursor, trip_id, viewer_id):
    """Other active participants of ``trip_id``, or None when the viewer is not one.

    Phone numbers are included only for people who enabled sharing, and only
    because the viewer is on the same trip.
    """
    cursor.execute(
        "SELECT 1 FROM trip_participants WHERE trip_id=%s AND user_id=%s AND participant_status='active'",
        (trip_id, viewer_id),
    )
    if cursor.fetchone() is None:
        return None
    cursor.execute(
        """
        SELECT u.user_id, u.full_name, p.participant_role,
               CASE WHEN prof.share_phone = 1 THEN prof.phone END AS phone
        FROM trip_participants p
        JOIN users u ON u.user_id = p.user_id AND u.account_status = 'active'
        LEFT JOIN user_profiles prof ON prof.user_id = u.user_id
        WHERE p.trip_id = %s AND p.participant_status = 'active' AND p.user_id <> %s
        ORDER BY p.participant_role = 'owner' DESC, u.full_name
        """,
        (trip_id, viewer_id),
    )
    people = cursor.fetchall()
    ratings = rating_summaries(cursor, [person["user_id"] for person in people])
    for person in people:
        person["rating"] = ratings.get(int(person["user_id"]))
    return people
