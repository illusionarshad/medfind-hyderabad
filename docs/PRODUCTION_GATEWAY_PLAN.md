# MedFind Hyderabad — Production Gateway and Abuse-Control Plan

**Status:** Design only; no hosting provider selected and no public API deployment approved.  
**Scope:** Protect the private CDCI-derived read-only reference API before any browser or mobile client is connected.

## 1. Current boundary

The FastAPI reference service is a private backend prototype. It reads a locally imported SQLite database in read-only mode. Search requires a server-side `MEDFIND_API_KEY`; browser CORS is disabled unless an explicit origin allow-list is configured.

The GitHub Pages site is a static research/evidence workspace. It must not call the private API directly with a shared secret. A secret embedded in JavaScript, HTML, an Android package, or a downloadable configuration file is not secret.

## 2. Required production topology

```text
Browser / mobile client
        |
        | HTTPS; user session or scoped client token
        v
Trusted API gateway / backend-for-frontend
        |  - authenticate user
        |  - enforce request limits
        |  - validate body and size
        |  - apply origin policy where relevant
        |  - redact sensitive data from logs
        |
        | private server-to-server credential
        v
MedFind FastAPI service
        |
        | read-only database account / filesystem
        v
Private CDCI-derived reference database
```

The gateway, not the public client, holds the MedFind service key. The API service and database should not be directly reachable from the public internet if the chosen host supports private networking. If private networking is unavailable, restrict ingress to the gateway using provider-supported network controls and an authenticated service-to-service channel.

## 3. Abuse controls required before launch

| Control | Required behavior |
|---|---|
| User authentication | Each operator has an individual account or a controlled store account; do not rely on a shared frontend API key. |
| Rate limiting | Enforce limits at the gateway using a shared/distributed counter or provider-native rate-limiting feature. |
| Burst control | Reject short bursts that exceed the configured allowance; return HTTP 429 and a retry hint. |
| Request validation | Preserve the API's 2–100 character query and 1–50 result limit bounds; enforce a small JSON body-size ceiling at the gateway. |
| Origin policy | Allow only the approved production website origin if browser access is needed. CORS is not authentication. |
| Service authentication | Gateway authenticates to FastAPI with the server-side key; rotate the key and keep it out of source control. |
| Network boundary | Do not expose the database file, SQLite port, DISB JAR, or Lucene indexes. |
| Logging | Record timestamp, route, response status, latency, request ID, and aggregate usage. Avoid storing raw medicine search terms or user-entered notes by default. |
| Monitoring | Alert on repeated 401/429/5xx responses, unusual request volume, latency, and database health failures. |
| Recovery | Encrypted backups, documented restore test, and a key-rotation procedure. |

### Rate-limit policy to configure and tune

Use gateway-enforced limits, not a Python in-memory counter. An in-memory counter resets on restart and is inconsistent across multiple instances.

A conservative pilot policy can start with a low per-user and per-IP allowance, a small burst allowance, and a separate stricter unauthenticated policy. Exact numeric thresholds must be selected after observing legitimate store usage and the hosting provider's capabilities. The gateway must support shared counters across instances; if it cannot, do not describe the control as production-grade.

Do not trust arbitrary `X-Forwarded-For` values. Only derive client IP from forwarding headers inserted by a known trusted proxy configured at the edge.

## 4. Privacy and data minimisation

Medicine searches can reveal sensitive inferences. The service should not collect patient names, phone numbers, prescriptions, diagnoses, or other patient identifiers. Do not add patient-level search history.

Default operational logs should not retain raw search text. If short-term debugging ever requires query samples, obtain an explicit operational decision, redact them, restrict access, and set a short retention period. Keep the local evidence notebook separate from server-side search logs.

## 5. API behavior at the gateway

- Forward only the required search route and health check.
- Require an authenticated user for search.
- Apply per-user and per-IP quotas and a maximum request body size.
- Forward `X-API-Key` only from the gateway to the private FastAPI service.
- Return a stable 429 response when throttled; do not silently retry searches.
- Keep the API's 401, 422, and 503 semantics understandable to the client.
- Do not cache personalised/authenticated responses in a shared public cache unless a deliberate cache policy has been reviewed.
- Health checks must reveal no database path, credentials, row contents, or internal infrastructure details.

## 6. Deployment gates

No public API deployment until all are checked:

- [ ] Hosting provider and monthly cost reviewed and approved.
- [ ] SNOMED CT Affiliate License and source attribution obligations reviewed.
- [ ] Private database import procedure and file integrity verified on the selected host.
- [ ] Gateway and FastAPI service-to-service authentication configured.
- [ ] User authentication and account recovery approach selected.
- [ ] Distributed rate limiting and trusted-proxy configuration tested.
- [ ] HTTPS, secret storage, key rotation, and least-privilege access configured.
- [ ] Logs reviewed to ensure raw medicine queries and patient data are not retained by default.
- [ ] Encrypted backup and restore test completed.
- [ ] CORS allow-list restricted to the final client origin.
- [ ] End-to-end tests cover authentication, rate limiting, invalid requests, service outage, and zero results.
- [ ] Security review completed before public launch.

## 7. Explicit non-goals

This gateway does not make CDCI data a live stock feed, a current MRP source, proof of product marketing authorisation, or proof of Hyderabad distributor authorisation. Those remain separate evidence workflows. It does not provide prescribing, dosing, diagnosis, or substitution recommendations.

## 8. Next implementation sequence

1. Select a hosting option only after cost approval.
2. Implement gateway authentication, distributed rate limiting, and private service ingress on that platform.
3. Deploy the API and private database without exposing source archives or database files.
4. Test the gateway end-to-end with synthetic medicine names only.
5. Connect the public client only after the deployment gates are satisfied.
