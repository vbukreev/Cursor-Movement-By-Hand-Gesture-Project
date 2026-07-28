# Security Testing & Hardening Plan

**Project:** AeroPoint – Gesture-Driven Cursor Control System
**Course:** Capstone II
**Team:**

| Name | Role | Email |
|---|---|---|
| Victoria Bukreev | Project Lead & System Integration | vbukreev@myseneca.ca |
| Kunal | Backend & Gesture Recognition Developer | k63@myseneca.ca |
| Aditi | Testing & Integration Developer | aditi2@myseneca.ca |
| Preksha Sharda | UI/UX & Documentation Developer | psharda3@myseneca.ca |

**Repository:** https://github.com/vbukreev/Cursor-Movement-By-Hand-Gesture-Project
**Document Version:** 1.1
**Last Updated:** 2026-07-21

---

## Table of Contents

1. [Context and Scope](#1-context-and-scope)
2. [Threat Identification](#2-threat-identification)
3. [Testing Techniques and Tools](#3-testing-techniques-and-tools)
4. [Authentication and Authorisation](#4-authentication-and-authorisation)
5. [Input Validation and Injection Testing](#5-input-validation-and-injection-testing)
6. [Data Security and Privacy Checks](#6-data-security-and-privacy-checks)
7. [Reporting and Risk Mitigation Plan](#7-reporting-and-risk-mitigation-plan)
8. [Implementation Roadmap: Concrete Hardening Steps](#8-implementation-roadmap-concrete-hardening-steps)
9. [Summary](#9-summary)

---

## 1. Context and Scope

AeroPoint is a local desktop application (Python 3.12, OpenCV, MediaPipe Hands, PyAutoGUI, PySide6) that reads webcam frames, detects hand landmarks, translates them into cursor movement, click, and scroll actions, and stores calibration and settings data locally. There is no server, no database, and, currently, no network transmission of user data.

This means the standard OWASP web checklist (SQL Injection, Cross-Site Scripting, session hijacking) does not apply directly. This plan adapts the course's security testing framework to a desktop, sensor-driven application while still addressing all categories required by the rubric. Where a category does not map cleanly onto AeroPoint's architecture (for example, "authentication"), the plan states that explicitly and substitutes the closest relevant control (such as OS-level permission boundaries) rather than forcing an irrelevant login system into the design.

A note on how to read this plan: at each control below, we state whether it is already implemented and verifiable in the current codebase, or whether it is a planned addition scoped for an upcoming milestone. We treat that distinction as part of the deliverable, not an afterthought: a security plan that can't tell the difference between "done" and "designed" isn't actually testable. Where a control is marked planned, Section 8 gives the concrete implementation steps and the priority it was assigned in Section 2.3, so the team has a ready-made backlog rather than a vague intention.

## 2. Threat Identification

### 2.1 Assets

| Asset | Description |
|---|---|
| Live webcam video stream | Raw camera frames processed in memory during a session |
| Hand landmark data | Coordinates derived from MediaPipe, biometric-adjacent data |
| Calibration profile | 4-corner calibration mapping, sensitivity/scroll-speed settings, stored locally |
| Cursor control channel | PyAutoGUI's ability to move the mouse and simulate clicks system-wide |
| Application source & dependencies | Python packages (OpenCV, MediaPipe, PyAutoGUI, PySide6) pulled from PyPI |
| GitHub repository | Source code, Issues, CI pipeline, Actions secrets (if any) |

### 2.2 Threats

- **Malicious or tampered calibration file:** out-of-range calibration values could crash the app or cause erratic, unintended cursor jumps.
- **Unintended system-wide cursor hijack:** a bug or malicious input causes PyAutoGUI to move or click outside expected bounds (such as dragging a window, clicking a destructive UI element).
- **Dependency supply-chain compromise:** a compromised or typosquatted PyPI package (OpenCV, MediaPipe, PyAutoGUI, PySide6, or a transitive dependency) executes arbitrary code at import time.
- **Local privacy exposure:** webcam frames or landmark data inadvertently logged or cached to disk and read by another local process or user.
- **Denial of tracking/loss of camera feed:** the camera disconnects or hand tracking is lost mid-use, and the app enters an unsafe state (for example, freezes the cursor mid-click-drag instead of releasing it).
- **Unsigned or unverified distributable:** if AeroPoint is packaged and shared in the future, a tampered build could be redistributed as if it were official.
- **Repository / CI compromise:** exposed secrets in GitHub Actions, or a malicious pull request modifying the CI pipeline.

### 2.3 Risk Prioritization and Testing Mapping

Risk is prioritized by likelihood × impact, and each risk is mapped directly to a testing focus so that Section 3 traces back to a concrete threat rather than a generic checklist item.

| Risk | Likelihood | Impact | Priority | Testing Focus |
|---|---|---|---|---|
| Uncontrolled cursor action on tracking loss / bad gesture data | High | High | Critical | Fail-secure behavioral testing, manual QA |
| Malformed calibration / config file | Medium | Medium | High | Input validation & boundary testing |
| Dependency supply-chain compromise | Low | High | High | Dependency scanning (pip-audit), SAST |
| Local privacy exposure (cached frames/landmarks) | Low | Medium | Medium | Data handling review, manual code review |
| Repo / CI secret exposure | Low | Medium | Medium | Secret scanning, least-privilege CI tokens |
| Unsigned/tampered distributable (future) | Low | Medium | Low (monitor) | Revisit if/when app is packaged for distribution |

## 3. Testing Techniques and Tools

The security testing strategy combines static application security testing, Dynamic Application Security Testing for Desktop Behaviour, manual code review, dependency scanning, and automated security test cases. SAST examines AeroPoint's source code without running the program. Dynamic testing examines the behaviour of the running desktop application under abnormal and adversarial conditions. Manual review focuses on security-sensitive logic that automated tools may not fully understand, particularly gesture recognition, calibration, camera handling, and operating-system cursor control.

| Technique | Purpose | Tool(s) |
|---|---|---|
| Static Application Security Testing (SAST) | Catch insecure patterns before runtime: unsafe file parsing, hardcoded paths, unvalidated input | `bandit` — **implemented**, runs on every PR/push via `.github/workflows/ci.yml` (`bandit -r src/ -ll`) |
| Dependency / supply-chain scanning | Detect known-vulnerable or malicious packages in `requirements.txt` | `pip-audit` — **implemented**, runs in CI (see Section 8.4); GitHub Dependabot alerts — still to be enabled in repo settings |
| Secret scanning | Prevent committed credentials/API keys | GitHub native secret scanning — to be enabled in repo settings |
| Manual code review | Human review of gesture-recognition and cursor-control logic, the highest-risk code path | GitHub PR review before merge to main |
| Fuzz / boundary testing | Feed out-of-range, malformed, or adversarial landmark coordinates and calibration values | pytest test cases in `tests/unit/test_cursor_mapping.py` and `tests/unit/test_controller.py` |
| Manual dynamic testing | Exercise the running app under real conditions (camera unplugged, poor lighting, hand leaving frame) | Manual test script executed by QA lead |
| Runtime GUI input testing (DAST-adapted) | No HTTP endpoints exist, so this substitutes for web DAST: validates PySide6 settings fields against bad input | Manual GUI testing, documented test cases |

## 4. Authentication and Authorisation

AeroPoint is a single-user local desktop application; there is no login, no multi-tenant account system, and no network-facing authentication surface. Rather than force-fit a login system that doesn't belong in this architecture, this section addresses the access-control questions that actually apply to a local, sensor-driven app.

### 4.1 OS-Level Access Control

**Planned.** AeroPoint's calibration and settings data should be stored inside the authenticated user's operating-system profile directory, such as `%APPDATA%` on Windows or the appropriate user configuration directory on macOS and Linux. The security test will verify that the file is not stored in a shared or world-writable location. Note: calibration is currently session-only and held in memory (`Calibrator.start()`/`step()`/`reset()` in `calibrator.py`, confirmed by code review and a repo-wide search for any file-write call — none exists); nothing is written to disk yet, so this section describes the control to add once persistence is implemented, not a control that exists today.

### 4.2 Least Privilege for Cursor Control

PyAutoGUI operates with the privileges of the user running AeroPoint. The application does not request or run with elevated (admin/root) privileges, since gesture-driven cursor control has no legitimate need for elevated access. Running elevated would let a bug or malicious input affect elevated-only UI (UAC prompts, system settings).

### 4.3 Camera Access Permission

The app relies on the OS-level camera permission prompt (both Windows and macOS gate webcam access per application) rather than attempting to bypass or suppress it. This is the actual authorization gate for AeroPoint's most sensitive input source.

### 4.4 CI/CD Authorization

GitHub Actions secrets (if the pipeline ever needs any, for signing a release build) are scoped to the minimum required permissions and never exposed in logs.

| Resource or Action | AeroPoint Application | Local OS User | Administrator Privilege Required? |
|---|---|---|---|
| Access active webcam stream | Yes, with OS permission | Yes | No |
| Control the user's cursor | Yes, while enabled | Yes | No |
| Read application settings | Yes | Yes | No |
| Modify another OS user's settings | No | No | No |
| Access elevated system interfaces | No | Only through OS controls | No |
| Store or transmit webcam recordings | No by default | User-controlled only | No |

AeroPoint follows least privilege by operating only with the permissions of the current user. It must not request administrator or root privileges.

### 4.5 Test Cases

- Verify the settings file is not created world-writable. *(Not yet applicable — no settings file exists on disk yet; revisit with Section 8.5's `platformdirs` work.)*
- Verify the app does not request elevation on any platform. **Verified by code review** — no elevation request anywhere in `src/`.
- Verify camera access fails gracefully, with a clear user-facing message, if OS permission is denied, rather than just failing. **Implemented and tested** — `TrackingPipeline.run()` in `src/pipeline.py` wraps `open_camera()` in a `try`/`except RuntimeError` and emits a `camera_error` signal instead of letting the worker thread crash; `MainWindow._on_camera_error()` in `src/desktop_app.py` surfaces it as a persistent status-bar message. Covered by `tests/unit/test_pipeline.py::test_camera_open_failure_emits_camera_error_without_crashing`.

## 5. Input Validation and Injection Testing

AeroPoint's "input" is not form fields; it is sensor data and configuration values. The table below identifies every input source, the validation rule that must be enforced, and the consequence of skipping it.

| Input Source | Validation Rule | Risk if Skipped |
|---|---|---|
| Hand landmark coordinates (MediaPipe) | Reject/clamp coordinates outside expected frame bounds; discard low-confidence detections | Erratic or out-of-bounds cursor jumps |
| Calibration 4-corner values | Validate corners form a non-degenerate quadrilateral (not identical/collinear points) | Divide-by-zero or extreme scaling in coordinate-mapping math |
| Sensitivity / scroll-speed settings | Enforce numeric type + min/max range once user-configurable settings are added (currently fixed constants in `settings.py`, no UI widget yet) | Negative/extreme values → unusable or erratic behaviour |
| Calibration/config file on disk (planned, not yet implemented; see Section 8.2) | Parse defensively; validate schema/types after load; never trust blindly | Crash on launch, or malformed value silently producing unsafe movement |
| Camera frame stream | Handle missing/dropped frames and unexpected resolutions in a graceful manner | App crash or inconsistent internal state mid-gesture |

**Verification status:** `cursor_mapping.py` already clamps normalized coordinates to `[0,1]` and guards the calibration-corner division with `max(1e-6, ...)`; `cursor_smoothing.py` caps the maximum one-frame cursor jump (`CURSOR_JUMP_LIMIT_PX`); `hand_tracker.py` passes `MIN_DET_CONF`/`MIN_TRK_CONF` to MediaPipe so low-confidence detections never reach the app. These guards are now covered by automated tests: `tests/unit/test_cursor_mapping.py::test_out_of_frame_landmark_stays_within_screen_bounds` and `::test_degenerate_calibration_does_not_divide_by_zero` feed exactly the adversarial inputs this table describes (out-of-`[0,1]` coordinates, collapsed calibration corners) and assert the output stays on-screen.

Test cases: extreme/negative calibration values; corrupted config JSON; hand leaving the frame mid-drag; rapid gesture toggling; zero or negative sensitivity settings. Each is checked for fail-secure behaviour (Section 8) rather than allowing bad data to propagate into `PyAutoGUI.moveTo()` / `click()` calls.

## 6. Data Security and Privacy Checks

| Concern | Control |
|---|---|
| Webcam video frames | Process in-memory only; never write raw frames to disk/logs by default. Any debug capture mode must be opt-in and disclosed. **Verified:** a repo-wide search found no `cv2.imwrite()` or equivalent call anywhere in `src/`. |
| Hand landmark data | Treat as biometric-adjacent. Do not persist beyond the session; do not transmit (no network calls today). **Verified:** no logging or file-write call touches landmark data. |
| Calibration/settings file | Planned: store locally, scoped to the OS user profile, not world-readable/writable. Not yet applicable; calibration is currently in-memory only, no file exists yet. |
| Encryption in transit | Not applicable today (no network transmission). Mandatory if telemetry/cloud sync is added later. |
| Logs / crash reports | Must not include raw frame data or full calibration coordinates; avoid unnecessary path/user disclosure. No logging framework is in use yet, so there is nothing to log frame/landmark data by accident today — revisit if logging is added. |
| Third-party library telemetry | Confirm OpenCV/MediaPipe are not phoning home; no telemetry flags enabled. |

This local-only-processing commitment is now also stated in `README.md` (Data Handling & Privacy section) so it is a documented contract, not just an assumption — any future feature that adds persistence, telemetry, or networking must revisit this section.

## 7. Reporting and Risk Mitigation Plan

- **Vulnerability log:** discovered issues are tracked as GitHub Issues tagged "security", with severity (Critical/High/Medium/Low) matching Section 2.3's prioritization.
- **Fix documentation:** each security-tagged Issue records the finding, root cause, the fix (or a justification if the risk is accepted, for instance "no network surface exists, so TLS is not applicable until telemetry is added"), and the pull request that closes it.
- **Re-testing:** after a fix merges, the specific test case that caught the issue is re-run and added permanently to the pytest suite / CI pipeline so it cannot silently regress.
- **Closure criteria:** a security Issue is closed only when the fix is merged to main, the CI pipeline (SAST + dependency scan + relevant test cases) passes, and the Testing & Integration lead signs off via PR review.
- **Cadence:** `pip-audit` and `bandit` now run automatically on every pull request via the existing GitHub Actions CI pipeline (implemented on `feature/security-plan-implementation`, alongside the pre-existing `flake8` and pytest suite); a manual review pass happens once per milestone.

### 7.1 Sample Vulnerability Log Entry

To make the process above concrete, the table below shows a real entry in the GitHub Issues vulnerability log, from finding through fix.

| Field | Entry |
|---|---|
| Issue ID / Title | #SEC-05: Camera permission denial crashes the capture thread |
| Severity | High (matches the graceful-failure test case in Section 4.5 / hardening item in Section 8.5) |
| Finding / Root Cause | Manual dynamic testing (denying camera permission at the OS level) showed the app had no user-facing error: `open_camera()` raised a `RuntimeError` from inside the capture thread with no surrounding `try`/`except`, so the failure was not caught or shown to the user as intended by Section 4.5. |
| Fix | **Implemented.** `open_camera()` is now wrapped in a `try`/`except RuntimeError` in `pipeline.py`, which emits a `camera_error` Qt signal the UI catches; `desktop_app.py` shows a persistent status-bar message instead of letting the thread crash. The same signal also fires if the camera disconnects mid-session (frame reads start returning `None`). |
| Re-test / Closure | A unit test (`tests/unit/test_pipeline.py::test_camera_open_failure_emits_camera_error_without_crashing` and `::test_frame_loss_mid_session_emits_camera_error_and_releases_camera`) denies camera access / simulates frame loss and asserts an in-app message fires rather than a crash, and is kept permanently in the pytest suite. Issue closes once this fix is merged to main and the Testing & Integration lead signs off on the PR. |

## 8. Implementation Roadmap: Concrete Hardening Steps

This section translates the plan into specific changes the team can implement in the codebase, ordered by priority.

### 8.1 Fail-Secure Cursor State (Critical) — hardened, test coverage added

This control already existed: `pipeline.py` calls `controller.release_all()` (which issues `pyautogui.mouseUp()` and clears the drag state) on every frame where no hand is detected, and on quit. The core fail-secure behaviour — not leaving a drag or click active when tracking is lost — was already in place. What was missing was automated proof.

**Added:** `tests/unit/test_controller.py` asserts `release_all()` calls `pyautogui.mouseUp()` and clears `dragging` when a drag was left active, and is a no-op otherwise. `controller.py` had zero test coverage before this.

Ground-truth note from this pass: `dragging`/`DRAG_HOLD_SECONDS` exist as scaffolding for a drag-and-drop gesture, but nothing in the current code path ever sets `dragging = True` — every pinch-release currently resolves to a plain debounced `click()`. So the "stuck drag" scenario isn't live yet, but the guard is exactly what will protect the feature once drag is wired up, which is why it's still worth locking in now.

- **Still open (optional hardening, not implemented):** a watchdog for the case where frames are still arriving but tracking confidence is low for several consecutive frames — MediaPipe's own thresholds only gate whether landmarks are returned at all, not a sustained-low-confidence-but-present case.

### 8.2 Defensive Calibration & Config Parsing (High, planned feature) — not applicable yet

AeroPoint does not currently persist calibration to disk; calibration is collected live each session via `Calibrator.start()`/`step()`/`reset()` in `calibrator.py`, confirmed by a repo-wide search for `open(`, `json.dump`, and `pickle` — none touch calibration data. There is no config file to attack today. The pattern below is what should be added if/when file-based calibration persistence is introduced, so the same defensive parsing applies from the start rather than being bolted on afterward.

```python
def load_calibration(path):
    try:
        with open(path) as f:
            data = json.load(f)
        corners = validate_corners(data["corners"])  # raises on degenerate quad
        sensitivity = clamp(data.get("sensitivity", DEFAULT_SENS), MIN_SENS, MAX_SENS)
        return Calibration(corners, sensitivity)
    except (json.JSONDecodeError, KeyError, ValidationError):
        log.warning("Invalid calibration file, falling back to defaults")
        return Calibration.default()
```

- `validate_corners()` rejects collinear or duplicate points and enforces a minimum bounding area.
- All numeric settings (sensitivity, scroll speed) should be clamped to a defined min/max on load; today these are fixed constants in `settings.py` with no user-facing widget, so this becomes relevant once the planned settings UI is built.
- Once implemented, a corrupted or missing config file should fall back to safe defaults instead of crashing on launch.

### 8.3 Landmark Coordinate Bounds Checking — verified, test coverage added

Most of this was already implemented: `cursor_mapping.py` clamps normalized coordinates to `[0,1]` before mapping to screen space, and `cursor_smoothing.py` caps the maximum one-frame cursor jump (`CURSOR_JUMP_LIMIT_PX`). MediaPipe's own confidence thresholds (`MIN_DET_CONF`, `MIN_TRK_CONF`) are already passed in via `hand_tracker.py`, discarding low-confidence detections before they reach the app.

**Added:** `tests/unit/test_cursor_mapping.py::test_out_of_frame_landmark_stays_within_screen_bounds` feeds out-of-`[0,1]` normalized coordinates and asserts the mapped cursor position stays on-screen; `::test_degenerate_calibration_does_not_divide_by_zero` feeds collapsed calibration corners (`min == max`) and asserts no crash and an on-screen result.

### 8.4 CI Pipeline Hardening (High) — implemented

`.github/workflows/ci.yml` now runs `bandit -r src/ -ll` and `pip-audit -r requirements.txt` on every pull request and push to main, in addition to the pre-existing `flake8` (critical errors only) and unit/integration test suites.

- **Added:** `bandit` CI step — currently clean (no medium/high findings against `src/`).
- **Added:** `pip-audit` CI step against `requirements.txt`. This surfaced one real finding: **PYSEC-2026-1805**, a denial-of-service vulnerability in `google.protobuf.json_format.ParseDict()` on deeply nested `Any` messages, in `protobuf==4.25.9`. This version is transitively pinned by `mediapipe==0.10.14`, which requires `protobuf<5`; no `protobuf` 4.x release fixes it (the fix is `5.29.6`+). **Accepted risk**, documented inline in `ci.yml` and suppressed via `--ignore-vuln PYSEC-2026-1805`: AeroPoint never calls `ParseDict()` on untrusted input — MediaPipe only uses protobuf internally for its own bundled model configuration, so there is no reachable attack path today. This should be tracked as its own GitHub Issue (severity: Low, accepted) and revisited when MediaPipe relaxes its protobuf pin.
- **Added:** all six previously-unpinned dependencies in `requirements.txt` (`opencv-python`, `pyautogui`, `numpy`, `PySide6`, `pytest`, `flake8`) are now pinned to the versions resolved and verified working together, alongside the already-pinned `mediapipe==0.10.14`.
- **Still to do (repo settings, no code change):** enable GitHub Dependabot alerts and native secret scanning on the repository.

Observation for the team (packaging hygiene, not itself a security finding): `mediapipe` pulls in `opencv-contrib-python` as a transitive dependency, which coexists uneasily with the directly-required `opencv-python` — both packages install into the same `cv2` namespace. This isn't fixed by pinning `requirements.txt` alone since `mediapipe` pulls its own dependency regardless; worth a follow-up discussion if reproducibility issues show up.

### 8.5 Least-Privilege & Local Storage (Medium) — partially implemented

- **Implemented:** camera permission denial (and mid-session camera loss) is now caught explicitly and surfaced as a clear in-app message rather than a silent no-op or crash (see Section 7.1).
- **Verified, no change needed:** the application does not request administrator or root privileges on any platform (confirmed by code review — no elevation call anywhere in `src/`).
- **Still planned:** store the calibration/settings file under the OS-appropriate user config directory (via Python's `platformdirs` library) instead of the working directory or a shared path — not yet applicable, since no settings file exists on disk yet (see Section 8.2/4.1).

### 8.6 Data Handling Discipline (Medium) — verified, documented

- **Verified:** a repo-wide search found no `cv2.imwrite()` call or any logging call that persists raw frame or landmark data anywhere in `src/`.
- **Verified:** no logging framework is currently in use in `src/`, so there is no INFO-level (or above) log line to leak frame or landmark data.
- **Added:** `README.md` now has a "Data Handling & Privacy" section stating AeroPoint processes video locally only and does not transmit data, framed explicitly as a contract that must be revisited if networked features are ever added.

### 8.7 Ongoing Practice

- Treat every new PR touching gesture recognition, calibration, or cursor control as requiring a security-focused review pass, not just a functional one.
- Revisit this plan at each milestone: new features (keyboard gestures, cloud sync) may reopen sections currently marked "not applicable."

## 9. Summary

AeroPoint's security posture centers on one theme: this is a local, single-user, sensor-driven application, so its real risks are fail-secure behaviour under sensor loss, defensive handling of local configuration data, and supply-chain hygiene, not the web-application threat model the course material defaults to. As of this revision, the highest-priority items from the original plan are implemented and test-covered: the fail-secure control for tracking loss during an active click-drag now has automated test coverage (`tests/unit/test_controller.py`), camera-permission failures and mid-session camera loss are caught and surfaced to the user instead of crashing the capture thread (`pipeline.py`, `desktop_app.py`, `tests/unit/test_pipeline.py`), and `bandit` and `pip-audit` now run on every pull request via the existing CI pipeline. The dependency scan immediately proved its value by surfacing a real transitive vulnerability (PYSEC-2026-1805 in protobuf, pinned by mediapipe) — documented as an accepted risk rather than silently ignored. What remains open is mostly features that don't exist yet to secure: on-disk calibration persistence (Section 8.2) and OS-profile-scoped settings storage (Section 4.1/8.5) stay correctly marked "planned" until those features are actually built, and Dependabot/secret-scanning remain a repository-settings step outside of code.
