# RelayFix 2.5 engineering notes

## Runtime

The browser uses React, strict TypeScript, Vite, local variable fonts, Lucide and a projected Canvas visualization. Zod validates all workspace reads, mutation acknowledgments and benchmark payloads. The client times out stale requests and asks the user to refresh before retrying a write.

FastAPI and Pydantic validate action names, revision numbers, evidence and response shapes. Model decisions must contain a strict boolean and an explanation. The proposed operation must be a bounded integer. Only the CSV verifier can apply an operation to the in-memory copy. This remains a synthetic demo with a shared reviewer key. Do not use real customer information.

The application reads its own state through SQLAlchemy Core with Psycopg 3 and PostgreSQL in every environment. Database work runs outside the async event loop. Each PostgreSQL process uses up to four retained and two overflow connections. AMP is a separate optional read using async Psycopg. Do not share application database credentials with the frontend.

## Upgrade and recovery

1. Before the first upgrade, make a backup. Use a database backup and test recovery in a separate database. Stop previous writers before migration.
2. Startup applies migrations in order. The first adopts existing workspace rows. The second moves decision history into relay_decision and preserves chronological order. Historical decisions occupy sequence numbers up to zero. New decisions use the current snapshot revision. PostgreSQL serializes migration startup with a transaction-scoped lock.
3. Check /health and open a prior session. Verify its latest approval and decision export. Run tests/hosted.py against the target URL in a separate test session.
4. Rollback requires restoring the backup together with the previous application build. There is no destructive automatic downgrade. Do not attach multiple unrelated apps to this database.

The workspace revision prevents simultaneous stale updates. A conflict returns HTTP 409. Each successful request through the middleware receives an X-Request-ID and a Server-Timing duration. A database failure returns 503. For uncertain external publications check Meko first and reconcile pending records before attempting another publication.

## Quality checks

From the root use Python 3.12 and Node 24.

```sh
python -m pip install -r requirements-dev.txt
ruff check .
ruff format --check .
python -m unittest discover -s tests -v
cd web
npm ci
npm run check
npm test
npm run build
```

Run browser and HTTP tests from the root as described in README.md and docs/RENDER.md. The GitHub workflow adds Docker image build and container checks against a disposable PostgreSQL service. The workflow has read-only repository permissions. Use isolated test databases and no production keys in CI.

## Verification scope

The release was exercised with local PostgreSQL 16, including competing writes and database-backed guest isolation. The legacy upgrade test uses a temporary PostgreSQL schema. Vitest checks response validation. Chromium tests cover widths 320, 390, 768, 1024 and 1440, file export, escalation, reviewer approval, reuse and reset. The provider test uses mocks. Deployment, external service entitlements, actual model spend and live Meko behavior require separate verification.

## Publication recovery in 2.1

A live verification assigns a unique approval reference and shows it in the preview. The server reserves the decision before the one-way provider operations. On a timeout or conflict, refresh and open the original ticket. Select Check publication with reviewer access. This searches shared knowledge for the approved text including its reference. It does not add or promote another memory. Only a matching result can activate the reserved fix. The original remote ID may be unavailable after recovery. The comparison uses the local source run ID.

If nothing was promoted, leave the ticket pending and have the operator inspect Meko. There is no automatic retry or cancellation after an uncertain external write. Use a new synthetic datapack for a clean rehearsal. Complete any pending 2.0 work before upgrading because previous previews lack unique approval references.

Performance links each successful reuse to the original decision ID. If that decision has left the 100-row history, the current ticket snapshot is eligible only if its ID still matches. A missing pair is counted. Human corrections show Reviewer as the source and carry the escalation trace. Read the count of withheld matches alongside the successful pairs.

## Measurement and review

The inbox selects an approved rule by topic. The active Inbox comparison must also match its origin run. Historical comparisons remain in Performance after retirement. The export includes up to 64 completed pairs and up to 100 retained provider failures. Those lists have independent retention windows. Conflicts, disconnects and interrupted requests may need separate accounting. A failed comparison cancels the sibling task. Providers may bill work already received.

The optional AMP policy runs during diagnosis and before accepting a reviewer correction, sending a new promotion or activating a reconciled entry. A rejected or unavailable gate cannot activate a new rule. A reviewer correction retains the parent decision ID and drops the original provider identifiers. Retiring a local rule preserves the Meko record and locks the decision against republication. Run a fresh investigation to obtain a new approval ID. Before upgrading, reconcile pending operations and rerun any previously retired source before publishing it again.

The stateless sample endpoint accepts one synthetic CSV string of at most 1,024 characters. It checks the same data against eight importer v2 operations without accepting an issue category. The sixDigitIds flag defaults to false and explicitly enables identifier padding. Exactly one eligible passing operation produces a preview. Zero or multiple matches require a reviewer. This path makes no provider calls and does not publish memory.
