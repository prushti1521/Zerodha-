BEGIN;
LOCK TABLE holdings IN SHARE ROW EXCLUSIVE MODE;
DO $$ BEGIN
 IF EXISTS (SELECT 1 FROM holdings GROUP BY user_id,name HAVING count(*) > 1) THEN
 RAISE EXCEPTION 'Duplicate holdings require manual reconciliation before migration';
 END IF;
END $$;
CREATE UNIQUE INDEX IF NOT EXISTS holdings_user_name_unique ON holdings(user_id,name);
ALTER TABLE orders ADD COLUMN IF NOT EXISTS idempotency_key text;
CREATE UNIQUE INDEX IF NOT EXISTS orders_user_idempotency_unique ON orders(user_id,idempotency_key) WHERE idempotency_key IS NOT NULL;
COMMIT;
