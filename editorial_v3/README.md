# Editorial v3 (draft-only candidate)
350 context-specific English terms mapped to Russian anchors. Anchors are advisory,
not semantic equivalence or final Russian inflections. No automated publishing.
Use protect_tickers before machine translation and restore_tickers only if all markers
survive exactly once. Numeric signature handles common scaled amounts; ambiguous decimal/group
separators, dates, signs, currencies in words, and prose quantities require human review.
Duplicate flags use canonical URLs and token Jaccard; no semantic model, no auto-drop.
Run: python -m unittest editorial_v3.test_quality -v

Neon candidate SQL restricts role to two functions, with a separate append-only
result table. It has not been applied to cloud. Audit PUBLIC/inherited grants and
test on isolated PostgreSQL before provisioning login credentials. Do not use database
owner in n8n. Use parameterized query SELECT nexus_editorial_v3.store_translation($1,$2,$3,$4)
and validate returned gateway id, original title, provider, review_required, sent and
publication_enabled before calling. Use one item per request, wait at least 22 seconds
between requests; 100/day, 3/rolling minute. Stop on errors; do not retry ambiguity.
No Telegram nodes, no schedule. Google gateway source is not modified.

n8n_candidate.json is an inactive, manual-only import candidate. It needs the
existing deployment URL and two separately provisioned credentials: PostgreSQL
least privilege, and HTTP Custom Auth with JSON body token injected by n8n.
Verify custom-auth body merge and bound parameters on staging before any real run.
The current gateway translates raw titles; placeholder protection is an offline
Python API and is not yet wired into this n8n path. Results remain untrusted drafts
until Python checks and independent editorial review. Prevent parallel manual
executions; gateway limits are the final safety boundary. Never use a paid plan.
