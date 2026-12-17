# Architecture Requirements Document (ARD)

## Document Metadata

- **Product/Application:** FanMate
- **Version:** 1.0

---

## 1. Architecture Summary

FanMate is a public, mobile-first browser prototype for one fictional stadium event. A single managed web service exposes one HTTPS origin. FastAPI serves the React build and a versioned, read-only scenario. React runs all three simulations—group reunion, seat swaps, and lost and found—in browser-tab memory. Returning to the event home preserves progress; refreshing starts a new run.

There are no accounts, database, live venue integrations, or participant-action telemetry. The architecture supports testing whether adult attendees can complete all three tasks and recognize that the outcomes are simulated. It does not establish readiness for live events.

## 2. Architecture Drivers

- PRD-FR-001 — One shareable event home connects the three flows and labels simulated outcomes in context.
- PRD-FR-002 — Show simulated member locations only during opt-in; keep the shared meeting point available without location sharing.
- PRD-FR-003 — Keep original seats assigned until the simulated ticket holder accepts and the mock venue approves.
- PRD-FR-004 — Support no match, possible match, and mock verification; reveal pickup instructions only after mock verification succeeds.
- PRD-NFR-001 — Support keyboard and screen-reader operation, readable contrast, and status cues that do not depend on color.
- PRD-NFR-002 — Supply fictional details and never request real personal information or device location.
- CON-001 — Keep delivery lean for a small business; there is no fixed budget cap or deadline.
- CON-002, CON-003, CON-004 — Keep the release within prototype scope, use fictional data only, and verify accessibility before usability testing.
- KPI-001 — The first unassisted study establishes the baseline. The target is at least 80% of participants both completing all three tasks and correctly identifying what was simulated.

## 3. Architecture Principles

1. Keep fictional scenario data read-only and participant progress local to the current tab.
2. Make simulated state transitions explicit. Screen rendering must follow the same consent, approval, and verification rules across visual and accessible views.
3. Reuse established repository and platform patterns where appropriate.
4. Keep presentation, orchestration, domain, integration, and persistence concerns separated.

## 4. System Context

### 4.1 Actors

- Adult stadium attendee / study participant — Opens the demo link and uses the event home and the three simulated flows without signing in.
- Tester / study facilitator — Checks the public link, exercises alternate outcomes through labeled demo controls, and records study observations outside the application.
- FanMate maintainer — Supplies the fictional scenario, deploys the build, configures managed health checks and logs, and investigates service failures.
- Fictional group members, ticket holders, and venue staff — Represented by scenario data and browser simulation rules; they have no accounts, staff interface, or external system connection.

### 4.2 External Systems

| ID | System | Purpose | Interface | Owner |
|---|---|---|---|---|
| EXT-001 | Managed web-service platform; provider selection TBD (ARC-OQ-001) | Hosts the service, terminates public HTTPS, checks readiness, and provides service logs | HTTPS/REST health probe; provider operations console for configuration and logs | Selected provider operates the platform; FanMate maintainer owns service configuration |

There are no external location, mapping, ticketing, venue, identity, lost-property, or analytics integrations.

## 5. Technology Stack

| Layer | Technology | Version/Constraint | Rationale |
|---|---|---|---|
| Frontend | React | Use the repository-supported React stack | Standard frontend technology stack for generated applications. |
| Backend | FastAPI | Use the repository-supported FastAPI stack | Standard backend API technology stack for generated applications. |
| Data | Versioned, repository-managed fictional scenario; browser-tab memory for progress | Read-only scenario API; no database or persistent browser storage for progress | Repeatable scenarios and independent test runs without storing participant activity. |
| Hosting | One managed web service | One public HTTPS origin; managed health checks and service logs; provider selected at deployment | Keeps the public demo and API on the same origin without operating separate services. |

## 6. Logical Architecture

### 6.1 Components

#### COMP-001 — React Event Experience

- **Responsibility:** Render event home, group, seat-swap, and lost-and-found views; supply labeled demo controls and report load errors, simulated outcomes, and next actions accessibly.
- **Inputs:** Read-only scenario, simulation state, and local attendee interactions.
- **Outputs:** Rendered screens, keyboard-operable controls, accessible status updates, and local simulation events.
- **Dependencies:** COMP-002 and COMP-003 via ARD-API-001 and ARD-API-003.
- **Repository Area:** `TBD` — ARC-OQ-003.

#### COMP-002 — Browser Simulation and Run State

- **Responsibility:** Apply the group consent, meeting-point, seat-swap, and lost-item transition rules; hold one run in memory. Keep transition logic separate from screen rendering.
- **Inputs:** Validated scenario, attendee actions, and labeled demo-control selections.
- **Outputs:** Current flow states and derived display data. No network writes.
- **Dependencies:** Scenario supplied through COMP-001.
- **Repository Area:** `TBD` — ARC-OQ-003.

#### COMP-003 — FastAPI Web and Readiness Service

- **Responsibility:** Serve the React build, publish the read-only scenario, and report readiness based on build and validated scenario availability.
- **Inputs:** HTTPS requests from browsers and managed probes, the React build, and the packaged scenario.
- **Outputs:** HTML and static assets, scenario JSON, readiness results, and sanitized service errors.
- **Dependencies:** COMP-004, the packaged React build, and EXT-001 in the public environment.
- **Repository Area:** `TBD` — ARC-OQ-003.

#### COMP-004 — Scenario Artifacts and Validation

- **Responsibility:** Maintain the versioned fictional scenario and validate its schema and cross-references before it is served.
- **Inputs:** Fictional event, group members, landmarks, seats, item details, and simulated outcomes maintained in the repository.
- **Outputs:** Validated scenario data or a validation failure for COMP-003.
- **Dependencies:** Repository-managed scenario and schema; no runtime external data sources.
- **Repository Area:** `TBD` — ARC-OQ-003.

### 6.2 Data Flow

1. The attendee opens the HTTPS demo link. FastAPI serves the React entry page and assets. React requests the versioned scenario from the same origin.
2. FastAPI returns only the validated fictional scenario. React initializes a fresh, in-memory run and renders the event home. If the scenario cannot load, the app shows an accessible error and retry action instead of initializing partial state.
3. React sends interactions to the local simulation. The simulation exposes a member's display location only while that member is sharing, and stores the meeting point independently. It replaces current seats only after both required approvals and exposes mock pickup instructions to the view only after successful verification.
4. The attendee can return to the event home and switch flows without losing progress. Alternate outcomes are selected through labeled demo controls. Refresh initializes default controls and a new run without reading or writing browser-persisted progress.
5. The managed platform probes readiness independently. Usability observations are recorded by the study team, not transmitted by the demo.

## 7. Architecture Decisions

### ARD-DEC-001 — Single-Origin Public Demo

- **Status:** Accepted
- **Related Requirements:** PRD-FR-001, PRD-NFR-002

**Decision**

Deploy the React build and FastAPI on one managed service and one public HTTPS origin. Anyone with the link can open the demo without signing in. Maintain local development and one public demo environment.

**Rationale**

A single link and no account setup reduce friction for unassisted testing. One service and origin reduce deployment and cross-origin configuration.

**Consequences**

- A service outage affects both the application and its scenario API. Readiness checks and the pre-session smoke check cover both surfaces.
- The link is public, not an access control. Every shipped artifact must be safe for public inspection.

**Alternatives Considered**

- Separate frontend and API hosting: not selected because it adds another deployment and cross-origin configuration.
- Access codes or individual accounts: not selected because the demo is designed for unauthenticated link access.

### ARD-DEC-002 — Versioned Read-Only Scenario and Volatile Run State

- **Status:** Accepted
- **Related Requirements:** PRD-FR-001, PRD-FR-002, PRD-FR-003, PRD-FR-004, PRD-NFR-002

**Decision**

Fetch a versioned, read-only scenario from FastAPI. React runs all actions in tab memory with no database, server session, or persistent browser progress. The normal walkthrough succeeds by default but still requires the attendee actions in each flow. Labeled demo controls make alternate outcomes repeatable; refresh resets the run.

**Rationale**

A shared scenario contract gives each participant a repeatable starting point. Local state avoids server-side collection and keeps runs independent.

**Consequences**

- Progress does not survive refresh or transfer between tabs or devices.
- The browser can inspect the fictional fixture. Consent and verification gates govern what the attendee interface shows, not access to secrets or real records.

**Alternatives Considered**

- Browser session storage: not selected because refresh must start a new run.
- Server-side sessions or a simulated-decision API: not selected because the browser owns simulation progress and decisions.
- Bundling the scenario into React: not selected because FastAPI publishes the versioned scenario.

### ARD-DEC-003 — Explicit Simulation Transition Rules

- **Status:** Accepted
- **Related Requirements:** PRD-FR-002, PRD-FR-003, PRD-FR-004, PRD-NFR-001

**Decision**

Model each flow with explicit states and transitions. In group reunion, select a meeting point independently of sharing; stopping sharing removes that member's location from both visual and accessible views. In seat swaps, move from ticket-holder pending to venue pending only on acceptance; approve only from venue pending. Either decline preserves original seats. In lost and found, an unmatched report stays open. A possible match enables mock verification; unsuccessful verification offers a retry using another supplied fictional detail and continues to withhold pickup instructions. Label simulated outcomes where shown.

**Rationale**

The same rules drive the UI, accessible status, and automated test expectations, so a screen change cannot bypass consent, approval, or verification.

**Consequences**

- Tests can exercise successful, alternate, and invalid transitions without timers, live staff, or integrations.

**Alternatives Considered**

- Independent screen flags or fixed screens without transitions: not selected because they can obscure or contradict pending states and prerequisites.

### ARD-DEC-004 — Managed Readiness and Minimal Operations Data

- **Status:** Accepted
- **Related Requirements:** PRD-FR-001, PRD-NFR-002

**Decision**

Use managed health checks and service logs. Readiness requires a responding FastAPI service, an available React build, and an available validated scenario. Keep service errors and health-check results only in application-controlled logs; disable routine access logs wherever the provider permits. Use the shortest supported retention and verify the link before each usability session.

**Rationale**

Readiness catches missing release artifacts before testing. Minimal logging is enough to diagnose demo startup and availability without collecting participant activity.

**Consequences**

- If provider-managed access logs cannot be disabled, record the unavoidable metadata and retention limits as part of provider selection. No participant actions may be sent to the server for logging.

**Alternatives Considered**

- Process-only readiness or manual checks alone: not selected because FastAPI can respond even when the attendee experience cannot load.
- External uptime alerts: not selected for the prototype.

### ARD-DEC-005 — Accessibility and Cold-Load Verification

- **Status:** Accepted
- **Related Requirements:** PRD-FR-001, PRD-NFR-001

**Decision**

Before usability testing, check keyboard operation, VoiceOver on iOS Safari, TalkBack on Android Chrome, and WCAG 2.2 AA contrast thresholds. A full WCAG audit is not required. Verify public cold-load usability in a repeatable mobile lab profile against ARD-OPS-001.

**Rationale**

Real assistive-technology checks test operability that automated scans alone cannot establish. A fixed lab profile makes cold-load results comparable across builds.

**Consequences**

- Release evidence must include manual accessibility results and the measured cold-load distribution; neither implies live-event readiness or full WCAG conformance.

**Alternatives Considered**

- Touch-only checks or a single screen-reader combination: not selected because the demo must be usable across the agreed combinations.
- Physical-phone-only performance testing: not selected as the primary method because the lab profile is easier to reproduce.

## 8. API and Integration Architecture

### ARD-API-001 — Read-Only Fictional Scenario

- **Type:** REST
- **Operation/Topic:** `GET /api/v1/scenario` (proposed route)
- **Provider:** COMP-003 using COMP-004
- **Consumers:** COMP-001
- **Authentication:** None; public, same-origin use by the application.
- **Versioning:** Proposed `v1` contract in the path and a scenario revision in the payload. Use a new contract version for incompatible changes.

**Request/Input Contract**

No request body, participant identifiers, query parameters, or credentials are needed.

**Response/Output Contract**

A successful JSON response contains the scenario revision, fictional event, group members and simulated locations, landmarks, original assignments and a swap candidate, and lost-item examples, match and verification fixtures, and mock pickup guidance. Stable fixture identifiers link related entries. Validate required fields and cross-references before serving the scenario. Treat the entire payload as public; the React simulation controls when details are presented in the attendee view.

**Error Handling**

If no validated scenario is available, return a service-unavailable status and sanitized error; never send partial fixtures or validation internals. Invalid or incompatible responses and network errors produce an accessible retry state in React. The read has no side effects and retries are safe. No mutation interface is exposed.

### ARD-API-002 — Service Readiness

- **Type:** REST
- **Operation/Topic:** `GET /health/ready` (proposed route)
- **Provider:** COMP-003
- **Consumers:** EXT-001 and FanMate maintainers
- **Authentication:** No application credentials; return minimal status only.
- **Versioning:** Stable operational route, separate from scenario contract versions.

**Request/Input Contract**

No request body or participant input.

**Response/Output Contract**

Return a success status with a minimal ready indication only when FastAPI responds, the packaged React entry and required build assets are available, and a validated scenario is available. The probe does not run browser journeys.

**Error Handling**

Return a service-unavailable status for unmet readiness conditions without exposing filesystem paths or validation diagnostics. A process or network failure is an unsuccessful probe. Repeated probes are read-only.

### ARD-API-003 — Demo Entry and Static Assets

- **Type:** File
- **Operation/Topic:** `GET /` and React build asset reads
- **Provider:** COMP-003
- **Consumers:** Participant and maintainer browsers
- **Authentication:** None.
- **Versioning:** Keep the entry link stable; serve entry and assets from the same deployed React build.

**Request/Input Contract**

Standard browser reads for the entry page and its referenced assets. No credentials, participant payloads, or permission grants are needed.

**Response/Output Contract**

Return the HTML entry and its static assets. React uses ARD-API-001 to render the fictional event. A static fallback must not replace API errors with HTML.

**Error Handling**

Return appropriate missing-resource responses for unavailable files. Reads are safe to retry; a full page reload starts a new run.

## 9. Data Architecture

### DATA-001 — Fictional Event Scenario

- **Purpose:** Share repeatable public fixtures for the event, group and landmarks, seats, and lost-and-found paths.
- **System of Record:** Versioned fixture maintained in the FanMate repository; validated at runtime before being published by COMP-003.
- **Classification:** Public.
- **Retention:** Retained with the scenario source and deployed artifacts; no participant data is written back to the fixture.
- **Key Relationships:** One event links group members and landmarks, ticket holders and assignments, and lost-item examples and simulated outcomes.

### DATA-002 — In-Memory Demo Run

- **Purpose:** Track member sharing, meeting point, current seats and swap status, report and verification status, and alternate-outcome selections.
- **System of Record:** COMP-002 in the active browser tab for the duration of that run.
- **Classification:** Public (fictional data only; not published or transmitted as participant telemetry).
- **Retention:** In memory only; discarded on refresh or tab close. No cookies, browser storage, or server-side storage for run progress.
- **Key Relationships:** Run state references DATA-001 fixture identifiers. Current seats and pickup visibility derive from validated transitions.

### DATA-003 — Service Errors and Health-Check Results

- **Purpose:** Diagnose service readiness and failures without recording participant actions.
- **System of Record:** EXT-001 managed service logs and health records.
- **Classification:** Internal operational data.
- **Retention:** Shortest period the provider supports. Provider-imposed access-log behavior and retention are TBD under ARC-OQ-001.
- **Key Relationships:** Records concern the service and readiness probes; they have no run or participant identifiers.

### Data Migration

- **Required:** No.
- **Approach:** Not applicable. Package fictional fixtures; do not import venue, location, ticketing, or lost-property records.

## 10. Security Architecture

### ARD-SEC-001 — Public, Read-Only, Fictional-Data Boundary

- **Related Requirements:** PRD-FR-001, PRD-NFR-002

The implementation must:

- Serve the public browser app and read-only interfaces over managed HTTPS. Supply fictional values for all interactions and label simulated outcomes in context.
- Limit exposed readiness output and scenario errors to non-sensitive status information. Keep attendee interactions in the browser.

The implementation must not:

- Request device location, invoke browser geolocation, ask for real personal or ticket details, or accept uploads or real claims.
- Expose mutation endpoints, request participant credentials, integrate with live venue systems, or include secrets in the build or scenario.

### ARD-SEC-002 — Operational Log Minimization

- **Related Requirements:** PRD-NFR-002

The implementation must:

- Restrict provider administration and service logs to authorized maintainers. Retain service errors and health results for the shortest supported period, and disable routine access logs where supported.

The implementation must not:

- Log participant actions, fictional details selected during a run, request bodies, participant identifiers, or secrets. Do not add product analytics, client session replay, or action beacons.

### Security Controls

- **Authentication:** No attendee authentication. Maintainers use provider-managed administrative authentication.
- **Authorization:** Public read access to the demo and scenario only; no attendee write operations or staff roles. Restrict platform administration and logs through provider access controls. UI simulation gates are not authorization boundaries.
- **Secrets Management:** No application secrets are needed for the demo. Keep any provider credentials in provider access mechanisms, not source, fixtures, or browser assets.
- **Encryption:** Managed HTTPS in transit for the public demo. No stored run or personal application data requires application-managed at-rest encryption. Confirm the provider's at-rest protection for its operational records at selection (ARC-OQ-001).
- **Audit Logging:** No participant-action audit trail. Managed service errors and health results are operational records only; do not add application audit events.
- **Dependency/CVE Scanning:** Enforced by BuildIQ's build checks
- **SBOM:** Not in scope for now

## 11. Reliability, Performance, and Scalability

### ARD-OPS-001 — Mobile Cold-Load Performance

- **Target:** Event home is usable within 3 seconds at the 95th percentile in cold-load tests with mobile network throttling. Usable means the fictional event is visible, the required scenario is loaded, and all three flow entry controls are operable.
- **Validation Method:** Against the public HTTPS URL, collect repeated cold-load timings from navigation start to that usable state with a fresh browser context and uncached assets for each run. Keep viewport, device profile, and throttled network profile fixed. Record the profile, sample count, and percentile method before running the test (ARC-OQ-002), then compare the measured p95 with the target.

### ARD-OPS-002 — Artifact-Aware Readiness

- **Target:** The readiness probe succeeds only when FastAPI responds and both the React build and validated scenario are available. Before each usability session, the public link must load the event home and each of the three flows must be reachable.
- **Validation Method:** Verify successful readiness with both artifacts present. Test missing build assets and missing or invalid scenarios independently and verify the probe does not report ready. Before each session, open the public link from a fresh browser context and check the event home and entry into each flow.

### ARD-OPS-003 — Accessible Flow Completion

- **Target:** All three flows support keyboard navigation and completion, VoiceOver on iOS Safari, and TalkBack on Android Chrome. Applicable text and non-text controls meet WCAG 2.2 AA contrast thresholds; statuses remain distinguishable without color.
- **Validation Method:** Walk all three flows with each agreed input or assistive-technology setup. Verify focus visibility and order, no focus traps, readable control names and announcements, text equivalents for group information, and status visibility in success and alternate states. Measure representative foreground/background pairs across interactive states and record the results.

Browser-local actions require no API calls after scenario load. No throughput, production availability, or live-event scale target is established for this prototype.

## 12. Observability

- **Logging:** Capture sanitized service errors and managed health-check results per ARD-DEC-004. Disable routine access logs wherever supported; use the shortest supported retention.
- **Metrics:** Use provider readiness results for operational health. Capture p95 cold-load timing in lab runs and KPI-001 in the usability study, not through product telemetry.
- **Tracing:** No distributed tracing or client session tracking for the prototype.
- **Alerting:** Use the managed health-check status and pre-session link verification. No external uptime alerting is required for this release.
- **Sensitive Data Restrictions:** No participant actions, identifiers, request payloads, location, entered details, or secrets in logs or telemetry. Identify unavoidable provider request metadata and limit access and retention under ARD-SEC-002.

## 13. Deployment Architecture

- **Environments:** Local development and one public HTTPS demo environment. No separate hosted staging environment.
- **Deployment Model:** Package the React build and versioned scenario with FastAPI on one managed web service. Configure the provider to probe ARD-API-002. Choose the provider at deployment (ARC-OQ-001).
- **Configuration Management:** Version the scenario, schema, and app configuration with the source; configure HTTPS, readiness probes, log settings, and retention in the managed platform. Keep React requests relative to the app origin. Packaging layout and startup command are TBD under ARC-OQ-003.
- **Rollback:** Not in scope for now
- **Infrastructure as Code:** Not in scope for now

## 14. Testing Architecture

Required test levels:

- **Unit tests:** Exercise allowed and disallowed transitions: opt-in and stop-sharing; meeting point independent of sharing; seat-holder and venue accept/decline outcomes; no match, successful verification, failed verification, and retry. Check that forbidden transitions cannot change seats or expose pickup guidance in the UI state.
- **Integration tests:** Verify FastAPI serves the React build and validated scenario, readiness handles missing or invalid artifacts, and React handles scenario unavailability with a retry state.
- **Contract tests:** Verify scenario version, required fields and referential integrity, and minimal error and readiness responses. Verify the browser and API agree on supported scenario versions.
- **End-to-end tests:** Open the shareable event home, complete all three default paths and agreed alternate outcomes, navigate across flows without losing progress, and verify refresh and separate tabs start independent runs. Complete keyboard, screen-reader, and contrast checks per ARD-OPS-003.
- **Security tests:** Verify public HTTPS, no geolocation permission or API call, no request for real data, no progress persistence, and no browser network writes during actions. Inspect exposed fixtures, error responses, and managed log settings against ARD-SEC-001 and ARD-SEC-002.
- **Performance tests:** Run the repeatable public-environment cold-load measurement in ARD-OPS-001 before usability testing.

Minimum quality expectations:

- **Coverage Threshold:** Enforced by BuildIQ's build checks
- **Blocking Security Severity:** Enforced by BuildIQ's build checks
- **Required Build/Lint Checks:** Enforced by BuildIQ's build checks

KPI-001 is a separate product study, not an automated build check. Record unassisted completion of a shared meeting point, an approved simulated seat assignment, and verified mock pickup instructions. Check comprehension of all three simulations and report the share meeting both criteria against the 80% target.

## 15. Architecture Constraints

- ARC-CON-001 — The implementation must follow the mandated technology stack in Section 5: React for the frontend and FastAPI for the backend.
- ARC-CON-002 — Keep scope lean for a small business: one fictional assigned-seat stadium, one public mobile-first browser demo, no live event operation or integrations, and no fixed deadline or budget cap (CON-001, CON-002).
- ARC-CON-003 — Use supplied fictional details only. Never request real personal information or device location, modify real tickets, or coordinate real lost-property claims (CON-003, PRD-NFR-002).
- ARC-CON-004 — Verify keyboard, screen-reader, contrast, and non-color status cues before usability testing. No project-specific regulatory requirement was supplied; these checks do not establish full WCAG conformance or live-deployment readiness (CON-004, PRD-NFR-001).
- ARC-CON-005 — Use one public HTTPS origin and a read-only scenario interface. Keep progress in tab memory; do not introduce a database, server session, or participant-action telemetry (ARD-DEC-001, ARD-DEC-002, ARD-DEC-004).

## 16. Risks and Trade-offs

| ID | Risk/Trade-off | Impact | Mitigation |
|---|---|---|---|
| ARC-RISK-001 | The single service is a shared failure point for the UI and scenario. | An outage or incomplete package can stop a study session. | Probe readiness for both artifacts and smoke-test the public link before each session. |
| ARC-RISK-002 | Anyone can inspect the public fixture, including later fictional outcomes. | UI visibility rules could be mistaken for privacy or authorization guarantees. | Keep all fixtures public-safe; document that browser gates are simulated. Do not reuse this trust model for live data. |
| ARC-RISK-003 | Refresh discards progress. | An accidental reload can interrupt a scored task. | Preserve state during normal navigation, explain refresh behavior in demo controls, and distinguish accidental resets in study notes. |
| ARC-RISK-004 | A scripted success path can obscure uncertainty at real events. | Prototype comprehension may be mistaken for real-world effectiveness. | Label all simulated outcomes, test alternate states, and interpret KPI-001 as prototype usability evidence only. |
| ARC-RISK-005 | Provider-level request logs may not be fully configurable. | Operational metadata may be retained even with app access logging disabled. | Confirm provider capabilities before selection, disable routine logging where possible, and use the shortest supported retention. |

## 17. Open Architecture Questions

Owner entries identify responsible roles, not named assignments (assumption).

| ID | Question | Owner | Status | Decision/Due Date |
|---|---|---|---|---|
| ARC-OQ-001 | Which managed provider will be used, what is its shortest retention, what request metadata cannot be disabled, and how does it protect operational logs at rest? | FanMate deployment owner | Open | At provider selection, before public deployment |
| ARC-OQ-002 | Which lab tool, mobile viewport and device profile, throttling profile, run count, and percentile calculation will define the reproducible cold-load measurement? | FanMate performance test owner | Open | Before the first performance verification |
| ARC-OQ-003 | What repository paths, packaged build layout, and launch command match the repository's React and FastAPI conventions? | FanMate implementation lead | Open | Before implementation and packaging |
| ARC-OQ-004 | What recruitment criteria beyond adult attendees, participant count, and scoring script will the first usability study use? Carries forward OQ-001. | FanMate usability study owner | Open | Before the first usability test |

The architecture resolves OQ-002 through the accessibility matrix and contrast criteria, OQ-003 through labeled controls and refresh reset, and OQ-004 through retry with another supplied fictional detail.

## 18. Feature Mapping

| Feature | Relevant Components | Decision IDs | Interface IDs | Security IDs |
|---|---|---|---|---|
| FEAT-001 — Event Home | COMP-001, COMP-002, COMP-003, COMP-004 | ARD-DEC-001, ARD-DEC-002, ARD-DEC-004, ARD-DEC-005 | ARD-API-001, ARD-API-002, ARD-API-003 | ARD-SEC-001, ARD-SEC-002 |
| FEAT-002 — Group Reunion | COMP-001, COMP-002, COMP-004 | ARD-DEC-002, ARD-DEC-003, ARD-DEC-005 | ARD-API-001 | ARD-SEC-001, ARD-SEC-002 |
| FEAT-003 — Seat Swaps | COMP-001, COMP-002, COMP-004 | ARD-DEC-002, ARD-DEC-003, ARD-DEC-005 | ARD-API-001 | ARD-SEC-001, ARD-SEC-002 |
| FEAT-004 — Lost and Found | COMP-001, COMP-002, COMP-004 | ARD-DEC-002, ARD-DEC-003, ARD-DEC-005 | ARD-API-001 | ARD-SEC-001, ARD-SEC-002 |