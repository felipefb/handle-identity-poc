-- Drafts allowed for the selected broker by the weekly pack's reminder precondition.
WITH people AS (
    SELECT 'brujula/' || broker || '/' || json_extract(record, '$.customer_reference') AS member_key,
           json_extract(record, '$.tax_id') AS tax_id, json_extract(record, '$.name') AS name
    FROM raw_capture
    WHERE source = 'brujula' AND kind = 'customers'
    UNION ALL
    SELECT 'aurora/' || broker || '/' || json_extract(record, '$.ref'),
           json_extract(record, '$.documento'), json_extract(record, '$.nome')
    FROM raw_capture
    WHERE source = 'aurora' AND kind = 'pessoas'
    UNION ALL
    SELECT 'crm/' || broker || '/' || json_extract(record, '$.contact_id'),
           json_extract(record, '$.tax_id'), json_extract(record, '$.full_name')
    FROM crm_contacts
), keyed AS (
    SELECT member_key,
           CASE WHEN COALESCE(tax_id, '') <> '' THEN 'id:' || tax_id
                ELSE 'name:' || name_key(name) END AS customer_key
    FROM people
), groups AS (
    SELECT customer_key, member_id(GROUP_CONCAT(member_key, CHAR(10))) AS customer_id
    FROM (SELECT customer_key, member_key FROM keyed ORDER BY member_key)
    GROUP BY customer_key
), policy_holders AS (
    SELECT 'brujula:' || broker || ':' || json_extract(record, '$.policy_number') AS policy_id,
           'brujula/' || broker || '/' || json_extract(record, '$.customer_reference') AS member_key,
           json_extract(record, '$.term_start') AS term_start
    FROM raw_capture
    WHERE source = 'brujula' AND kind = 'policies'
    UNION ALL
    SELECT 'aurora:' || broker || ':' || json_extract(record, '$.numero_apolice'),
           'aurora/' || broker || '/' || json_extract(record, '$.segurado_ref'),
           SUBSTR(json_extract(record, '$.inicio_vigencia'), 7, 4) || '-' ||
           SUBSTR(json_extract(record, '$.inicio_vigencia'), 4, 2) || '-' ||
           SUBSTR(json_extract(record, '$.inicio_vigencia'), 1, 2)
    FROM raw_capture
    WHERE source = 'aurora' AND kind = 'apolices'
), deadlines AS (
    SELECT 'brujula:' || broker || ':' || json_extract(record, '$.policy_number') || ':' ||
           json_extract(record, '$.receipt_number') AS receipt_id,
           'brujula:' || broker || ':' || json_extract(record, '$.policy_number') AS policy_id,
           COALESCE(NULLIF(json_extract(record, '$.grace_end'), ''),
                    json_extract(record, '$.due_date')) AS deadline
    FROM raw_capture
    WHERE source = 'brujula' AND kind = 'receipts'
    UNION ALL
    SELECT 'aurora:' || broker || ':' || json_extract(record, '$.numero_apolice') || ':' ||
           json_extract(record, '$.id_cobranca'),
           'aurora:' || broker || ':' || json_extract(record, '$.numero_apolice'),
           CASE WHEN COALESCE(json_extract(record, '$.vencimento'), '') <> '' THEN
               SUBSTR(json_extract(record, '$.vencimento'), 7, 4) || '-' ||
               SUBSTR(json_extract(record, '$.vencimento'), 4, 2) || '-' ||
               SUBSTR(json_extract(record, '$.vencimento'), 1, 2) END
    FROM raw_capture
    WHERE source = 'aurora' AND kind = 'cobrancas'
), eligible_customers AS (
    SELECT DISTINCT g.customer_id
    FROM receipts AS r
    JOIN deadlines AS d ON d.receipt_id = r.receipt_id
    JOIN policy_holders AS p ON p.policy_id = d.policy_id
    JOIN keyed AS k ON k.member_key = p.member_key
    JOIN groups AS g ON g.customer_key = k.customer_key
    WHERE r.broker = :broker AND r.status = 'outstanding' AND r.amount_cents > 0
      AND COALESCE(d.deadline, DATE(p.term_start, '+30 days')) < :as_of
)
-- The queue keeps existing drafts from both brokers and adds this broker's run.
SELECT :broker AS broker, :as_of AS as_of, COUNT(*) AS drafts_allowed,
       COUNT(*) + (SELECT COUNT(*) FROM saved_drafts) AS draft_queue
FROM eligible_customers AS e
WHERE NOT EXISTS (
    SELECT 1 FROM desk_notes AS n
    WHERE n.customer_id = e.customer_id AND LOWER(n.text) LIKE '%hold collections%'
);
