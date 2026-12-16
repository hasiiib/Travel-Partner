-- Phone numbers on user_profiles are now a sign-in identifier, so each number
-- may belong to only one account. Repeatable: safe to run more than once.
USE travel_companion;

-- If two accounts already share a number, the oldest account keeps it and the
-- later accounts' copies are cleared so the unique key can be created. The
-- affected users can re-add a different number from their profile.
UPDATE user_profiles p
JOIN (
    SELECT phone, MIN(user_id) AS keep_user_id
      FROM user_profiles
     WHERE phone IS NOT NULL
     GROUP BY phone
    HAVING COUNT(*) > 1
) duplicate_phone ON duplicate_phone.phone = p.phone AND p.user_id <> duplicate_phone.keep_user_id
SET p.phone = NULL;

SET @has_phone_key := (
    SELECT COUNT(*) FROM information_schema.statistics
     WHERE table_schema = 'travel_companion' AND table_name = 'user_profiles'
       AND index_name = 'uq_user_profiles_phone'
);
SET @ddl := IF(@has_phone_key = 0,
    'ALTER TABLE user_profiles ADD CONSTRAINT uq_user_profiles_phone UNIQUE (phone)',
    'DO 0');
PREPARE add_phone_key FROM @ddl;
EXECUTE add_phone_key;
DEALLOCATE PREPARE add_phone_key;
