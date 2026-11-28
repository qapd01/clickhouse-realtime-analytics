-- Lab 05: Checkpoint
SELECT
    event_type,
    sum(event_count) AS total_events,
    uniqMerge(unique_users) AS unique_users
FROM lab05.hourly_stats
GROUP BY event_type
ORDER BY event_type;
