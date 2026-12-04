-- CHECK: duplicate_event_id
SELECT event_id AS record, 'Event ID appears ' || COUNT(*) || ' times' AS detail
FROM events GROUP BY event_id HAVING COUNT(*) > 1;

-- CHECK: duplicate_stage
SELECT journey_id AS record, 'Repeated stage: ' || event_type AS detail
FROM events GROUP BY journey_id, event_type HAVING COUNT(*) > 1;

-- CHECK: campaign_mapping
SELECT CAST(e.row_num AS TEXT) AS record, 'Partner/campaign/product tuple is not approved' AS detail
FROM events e LEFT JOIN mappings m
ON e.partner_id=m.partner_id AND e.campaign_id=m.campaign_id AND e.product_id=m.product_id
WHERE m.partner_id IS NULL;

-- CHECK: attribution_continuity
SELECT journey_id AS record, 'Attribution changes within journey' AS detail
FROM events GROUP BY journey_id
HAVING COUNT(DISTINCT partner_id)>1 OR COUNT(DISTINCT campaign_id)>1 OR COUNT(DISTINCT product_id)>1;

-- CHECK: missing_predecessor
SELECT e.journey_id AS record, e.event_type || ' has no required predecessor' AS detail
FROM events e WHERE e.event_type IN ('application','approval','funded') AND NOT EXISTS (
SELECT 1 FROM events p WHERE p.journey_id=e.journey_id AND p.event_type=CASE e.event_type
WHEN 'application' THEN 'click' WHEN 'approval' THEN 'application' WHEN 'funded' THEN 'approval' END);

-- CHECK: event_order
SELECT e.journey_id AS record, e.event_type || ' precedes its required predecessor' AS detail
FROM events e JOIN events p ON p.journey_id=e.journey_id AND p.event_type=CASE e.event_type
WHEN 'application' THEN 'click' WHEN 'approval' THEN 'application' WHEN 'funded' THEN 'approval' END
WHERE e.event_time<>'' AND p.event_time<>'' AND julianday(e.event_time)<julianday(p.event_time);
