EXPLAIN SELECT id, original_url FROM links WHERE short_code = 'abc1234';

EXPLAIN SELECT id, type FROM jobs WHERE status = 'queued' ORDER BY created_at LIMIT 20;

EXPLAIN SELECT day, clicks FROM daily_link_stats WHERE link_id = 42 ORDER BY day DESC LIMIT 30;
