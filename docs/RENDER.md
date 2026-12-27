# Publish RelayFix on Render

The public site uses one Docker web service and one private PostgreSQL instance. FastAPI serves the compiled React files and the API on the same origin. Visitors use a current browser with JavaScript and first-party cookies enabled. No local Python, Node, database, or service credentials are needed on visitor computers.

## Deployment

1. Extract the ZIP. Commit the contents of the RelayFix folder to your own GitHub repository. Confirm render.yaml, package source under web, Dockerfile and requirements.txt are directly inside the repository root. Include web/package-lock.json and web/public. Do not upload any secrets or database backups.
2. In [Render Blueprints](https://dashboard.render.com/blueprints), connect the repository and choose the Blueprint file. For a trial, select render-free.yaml if your workspace is eligible. For a paid persistent deployment select render.yaml. Review region, availability, compute and storage prices before approving. Do not create both unless you intend to manage two deployments.
3. Wait for the database and web service to become ready. The PostgreSQL internal URL is injected by Render. Check the public address displayed on the web service. The /health route should report a connected database with engine postgresql. A healthy database alone does not verify Meko, AMP or the model.
4. Open the address on another device or in a private window and run the guided tickets. For an automated check run the following in the project environment. Replace the URL with your real service address.

    python tests/hosted.py https://YOUR-SERVICE.onrender.com

The check creates a disposable sandbox, verifies two successful handoffs, confirms a second visitor starts empty and resets the first session. It never asks for a production key. If a browser refuses cookies, the sandbox cannot save state.

## Real Meko demonstration

1. Use the server settings described in README.md. Store secrets only in Render. Switch RELAY_MODE to live in the chosen Blueprint only after secrets and a synthetic datapack are configured. Keep the dashboard secret settings intact during sync.
2. Open the root URL, use the key icon for reviewer access and run the guided scenario. Only the owner should use the reviewer secret. Public visitors can see the synthetic results, including trace identifiers. Do not use real customer records.
3. For hands-on use by judges share the same URL with /?demo=1 appended. This separate mode uses local rules, with no model billing and no access to the shared live workspace. A visitor can return to the public live results. The local mode does not count as live Meko proof.
4. Walk through #101, #102, #103 and #107 as described in README.md. Record the actual Meko portal, agent IDs and shared record. Check the comparison in Performance. Retain the exported pairs JSON, raw timestamps and model usage. If a provider does not supply counts, report them as unavailable. Check both successful and rejected cases. Never use local timing figures as cloud savings.
5. If the hosted URL opens but the service reports errors, inspect Render logs and the database reference. For cold starts allow time to wake. For 403 check reviewer permissions. For 409 refresh a stale tab, or reconcile an uncertain promotion in the Meko portal before continuing. For 502 check API quotas, expected MCP response shape and AMP allowlisting.

Free web services may sleep after 15 minutes of inactivity. Free Render Postgres expires after 30 days. Check judging and demo dates before choosing this profile. A service in Singapore is one deployment reachable over public HTTPS, not a multi-region availability guarantee.

[Official Render documentation](https://render.com/docs/web-services) · [Free limits](https://render.com/docs/free) · [Blueprint spec](https://render.com/docs/blueprint-spec)
