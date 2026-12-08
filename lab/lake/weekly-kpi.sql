-- Owed balance for the weekly broker pack, in one currency.
WITH displayed AS (
    SELECT r.*, COALESCE(t.status, r.status) AS displayed_status
    FROM receipts AS r
    LEFT JOIN team_reports AS t ON t.receipt_id = r.receipt_id
)
SELECT :broker AS broker, :currency AS currency, :as_of AS as_of,
       ROUND(COALESCE(SUM(amount_cents), 0) / 100.0, 2) AS owed_total
FROM displayed
WHERE broker = :broker AND currency = :currency
  AND displayed_status = 'outstanding'
  AND amount_cents > 0;
