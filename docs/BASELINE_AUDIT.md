# Baseline audit

Static inspection of master tree 516654936186b7ae5e51b0158633daad7424deb0 and backend/server.js, schema.sql, package.json. Runtime baseline not executed: no repository checkout or PostgreSQL runtime connected to this GitHub session.

Existing backend uses bcrypt, PostgreSQL sessions, parameterized SQL, session-scoped reads and transaction locks. Findings: floating-point cash arithmetic; client-supplied prices; no unique holding key; no order idempotency; startup schema mutation; CORS alone does not reject cross-origin writes; positions are not updated by order execution. Existing features must be regression tested before merge.
