USE travel_partner;
CREATE INDEX idx_activity_actor_created ON activity_logs (actor_user_id, created_at);
