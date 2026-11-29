-- Lab 05 Checkpoint: เทียบผลรวมจาก MV (hourly_revenue) กับ query จาก raw ตรงๆ ต้องเท่ากันเป๊ะ
SELECT
    'from_raw' AS source,
    count() AS orders,
    uniq(user_id) AS buyers,
    sum(amount) AS total_revenue
FROM shopflow.mv_raw_events
WHERE event_type = 'purchase'
UNION ALL
SELECT
    'from_mv',
    sum(event_count),
    uniqMerge(unique_users),
    sum(revenue)
FROM shopflow.hourly_revenue;
