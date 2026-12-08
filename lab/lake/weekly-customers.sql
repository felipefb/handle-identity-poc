-- Customer population across both broker books in the weekly pack.
-- customer_key() and the `people` view come from lake/run.py, which delegates to rules/identity.py
-- (the same rule Cobro uses). Broker scope is now a rule parameter, not part of this query.
WITH customer_keys AS (
    SELECT DISTINCT customer_key(source, broker, ref, tax_id, name, birth_date) AS customer_key
    FROM people
)
SELECT 'all brokers' AS scope, :as_of AS as_of, COUNT(*) AS customers, rule_version() AS rule_version
FROM customer_keys;
