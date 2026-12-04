# Research Operations, Google identity, and database safety (v0.8.0)

## Why the SQLite database may appear small

Downloaded SEC filings and publisher pages are stored as SHA-256-addressed `.bin` files in `acquisition-blobs/` and `observation-blobs/` beside the SQLite database. SQLite holds indexed provenance, research tasks, reviewed decisions, propositions, and metadata. Active writes may also live in a sibling SQLite WAL (`commons.sqlite3-wal`). The main database's size is **not** the same as the research archive's size or acquisition throughput.

The **My Atlas & Operations** tab displays all four components separately, along with unique downloaded documents, acquired source records, provisional excerpts, and job counts. Five-minute storage samples and minute-level network aggregates are retained for 14 days. Samples start when v0.8.0 runs; older outbound requests cannot be reconstructed.

The public API `/api/telemetry` returns aggregated network statistics grouped by minute, hostname and pipeline, *not* the initiating user IDs. `/api/me/telemetry` requires sign-in and shows only the signed-in contributor's activity. `/api/admin/telemetry/users` requires the separate administrator bearer token and shows pseudonymous user IDs and system/anonymous activity. Neither IP addresses nor full URLs are stored in these new network counters.

These counters record server-initiated public-source fetches (including robots checks and failures). They **do not** measure outbound requests from visitor browsers or every internal Python/database operation. A job that was automatically queued by the server is system work. If a visitor initiated a job anonymously it is attributed to `anonymous`; if that visitor had signed in, the server attributes the job's future fetches to that local account ID. This remains attribution of the *request*, not proof the user owns the acquired information.

## Use an existing research database safely

For a v0.7.2-to-v0.8.0 upgrade, first stop the previous server cleanly and back up the SQLite file and both sibling blob directories. The server will automatically add only the new user and telemetry tables, without resetting your organization, publication, or contribution tables. These additions are designed to be idempotent.

**Always use an absolute path and fail closed on upgrades:**

```bash
DB="/home/dafe/Downloads/polyhedra-catbox-v0.6.1-operator-review-desk/polyhedra-catbox/data/commons.sqlite3"
test -f "$DB" || { echo "Missing existing DB: $DB"; exit 1; }
python -m polyhedra.webapp --db "$DB" --require-existing-db \
  --host 127.0.0.1 --port 8766 --admin-token-file ~/.cca-admin-token
```

If `$OLD_DB` was exported in a previous terminal but is now empty, `--db "$OLD_DB"` can point to an empty string. Earlier releases could open a new temporary database and show only the bundled Vaisala sample. **v0.8.0 refuses to start in this case** and prints the resolved database path and organization count on every successful startup.

To locate existing database files if you have multiple extracted releases:

```bash
find "$HOME/Downloads" -path '*/data/commons.sqlite3' -type f -print
```

Inspect a candidate **read-only** with Python (`sqlite3.connect('file:/full/path?mode=ro', uri=True)`) before selecting it. If your old database has changed over several releases, choose the copy with your real organizations and publications; do not overwrite any candidate until you have a backup. Never move blob files away from the chosen database without updating its storage directory.

## Optional Google OpenID Connect sign-in

1. In the [Google Cloud Console](https://console.cloud.google.com/apis/credentials), create or choose a Cloud project and configure the OAuth consent screen / branding. Register a **Web application** OAuth client.
2. Add an **Authorized redirect URI** that exactly matches your Atlas callback, such as `http://127.0.0.1:8766/auth/google/callback` for loopback local testing or `https://your-hostname.example/auth/google/callback` for a public HTTPS deployment. Do not register arbitrary redirect URLs.
3. Install optional dependencies in your environment: `python -m pip install -r requirements-auth.txt`.
4. Set private environment variables (do not commit secrets):

   ```bash
   export CCA_GOOGLE_CLIENT_ID='your-web-client-id'
   export CCA_GOOGLE_CLIENT_SECRET='your-web-client-secret'
   export CCA_GOOGLE_REDIRECT_URI='http://127.0.0.1:8766/auth/google/callback'
   ```
5. Restart the Atlas with your verified existing database using `--require-existing-db`. Open **My Atlas & Operations → Sign in with Google**.

The server uses an authorization code flow with PKCE, state and nonce checks; verifies signed Google ID tokens (signature, issuer, expiration and audience through `google-auth`); stores only a stable Google subject reference and a rotating local session with a CSRF secret. Google API tokens are not retained and no Mail, Calendar or Drive access is requested. Logout invalidates the local session. Browser view preferences and personal research priorities are associated with that user's local account, and are independent of what gets published to the shared public archive.

**Security note:** This is an experimental single-server implementation. For public deployment, use end-to-end HTTPS at the ingress, protect Google client secrets, keep reverse-proxy logs from recording OAuth callback query strings, apply strong request rate limits, and arrange a security review. Google login is **not** an operator privilege and never substitutes for the separate publication administrator token. Existing guest workflows still operate without any Google connection.

Official protocol documentation: https://developers.google.com/identity/openid-connect/openid-connect

