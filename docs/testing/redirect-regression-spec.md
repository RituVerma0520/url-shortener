# Redirect regressions — pending, not ported or run

Captured from redirect.test.js before the Phase 1 reset. Implement and test
at the reader in Phase 3, repeat HTTP assertions through the gateway in
Phase 5 and exercise deletion races in Phase 7. Use real Redis and PostgreSQL
plus controlled clocks and fault injection for precise races.

Use manual redirects. Every response below has Cache-Control: no-store and
an empty body. Only 302 carries Location, exactly
`https://example.org/a%20b?x=1&y=2#section`. Require Content-Length: 0 on 302.

1. At 1000 ms a miss for abc expiring at 1500 reads SQL once and caches
   with PXAT 1500. Both miss and hit return 302 with only one SQL read total.
   At 1500 even a retained entry cannot redirect. With the expired row present
   both stale and cold reads return 410 and no expired row is repopulated.
   Legacy stale hits skipped SQL. Current deletion rules require checking
   PostgreSQL when existence is ambiguous (404 after physical removal).
2. With null expiry and configured 5000 ms TTL, a miss at 1000 returns
   302 and writes PXAT 6000.
3. bad! returns 400 without SQL. Valid missing code returns 404 after one lookup.
4. With both Redis GET and SET failing, SQL still yields 302 at 1000 and
   410 at 1501 for abc (two SQL reads).
5. Advance time from 1000 to 1500 during cache population. The final
   expiration check must yield 410 without Location.
