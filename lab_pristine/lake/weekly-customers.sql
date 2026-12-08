-- Customer population across both broker books in the weekly pack.
WITH people AS (
    SELECT broker, 'brujula/' || broker || '/' || json_extract(record, '$.customer_reference') AS member_key,
           json_extract(record, '$.tax_id') AS tax_id, json_extract(record, '$.name') AS name
    FROM raw_capture
    WHERE source = 'brujula' AND kind = 'customers'
    UNION ALL
    SELECT broker, 'aurora/' || broker || '/' || json_extract(record, '$.ref'),
           json_extract(record, '$.documento'), json_extract(record, '$.nome')
    FROM raw_capture
    WHERE source = 'aurora' AND kind = 'pessoas'
    UNION ALL
    SELECT broker, 'crm/' || broker || '/' || json_extract(record, '$.contact_id'),
           json_extract(record, '$.tax_id'), json_extract(record, '$.full_name')
    FROM crm_contacts
), customer_keys AS (
    SELECT DISTINCT broker,
           CASE WHEN COALESCE(tax_id, '') <> '' THEN 'id:' || tax_id
                ELSE 'name:' || name_key(name) END AS customer_key
    FROM people
)
SELECT 'all brokers' AS scope, :as_of AS as_of, COUNT(*) AS customers
FROM customer_keys;
