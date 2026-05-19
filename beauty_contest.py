#!/usr/bin/env python3
"""
beauty_contest.py
Keynesian Beauty Contest — Blockchain & Fintech course
Streamlit app: Commit · Reveal · Consensus & Results

Commit deadline : 21 March 2026  23:59:59 Europe/Paris  (22:59:59 UTC)
Reveal opens    : 22 March 2026  00:00:00 Europe/Paris  (23:00:00 UTC)

Run with:
    streamlit run beauty_contest.py
"""

import hashlib
import csv
import io
import requests
import streamlit as st
from datetime import datetime, timezone

# ── Configuration ─────────────────────────────────────────────────────────────

API_DEFAULT = (
    "https://script.google.com/macros/s/"
    "AKfycbyNZNOE1DYNbd4GbGTISJsGrnJ4PYCuip0yjSw3Lr8KkD6-kadKI9mfpKNfiAHEWb0Osw/exec"
)

COMMIT_DEADLINE_UTC = datetime(2026, 3, 21, 22, 59, 59, tzinfo=timezone.utc)
REVEAL_OPEN_UTC     = datetime(2026, 3, 21, 23,  0,  0, tzinfo=timezone.utc)


# ── Helpers ───────────────────────────────────────────────────────────────────

def sha256(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()

def now_utc() -> datetime:
    return datetime.now(timezone.utc)

@st.cache_data(ttl=30)
def fetch_csv(url: str) -> list[dict]:
    r = requests.get(url, timeout=20)
    r.raise_for_status()
    reader = csv.DictReader(io.StringIO(r.text))
    return [row for row in reader]


# ── Page config ───────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Beauty Contest · Blockchain Game",
    page_icon="🎯",
    layout="centered",
)

st.title("🎯 Keynesian Beauty Contest")
st.caption("Blockchain & Fintech course — Commit · Reveal · Consensus")

# ── Sidebar: API URL + clock ──────────────────────────────────────────────────

with st.sidebar:
    st.header("⚙️ Configuration")
    api = st.text_input("API URL", value=API_DEFAULT,
                        help="Paste your Google Apps Script /exec URL from info.txt")

    st.divider()
    current = now_utc()
    st.caption(f"**UTC now:** {current.strftime('%Y-%m-%d %H:%M:%S')}")

    commit_open   = current <= COMMIT_DEADLINE_UTC
    reveal_open   = current >= REVEAL_OPEN_UTC

    st.caption(f"**Commit window:** {'🟢 Open' if commit_open else '🔴 Closed'}")
    st.caption(f"**Reveal window:** {'🟢 Open' if reveal_open else '🟡 Not yet open'}")

    st.divider()
    st.markdown("""
**How it works**
1. 🔒 **Commit** your guess as a hash
2. 🔓 **Reveal** your values in class
3. ⚙️ **Consensus** verifies & merges
4. 🏆 Closest to **⅔ of the average** wins
""")

# ── Tabs ──────────────────────────────────────────────────────────────────────

tab_commit, tab_reveal, tab_consensus = st.tabs(["🔒 Commit", "🔓 Reveal", "🏆 Consensus & Results"])


# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — COMMIT
# ══════════════════════════════════════════════════════════════════════════════

with tab_commit:
    st.subheader("Phase A — Commit")
    st.write("Lock in your guess before the deadline. Only its hash is published.")

    current = now_utc()
    if current > COMMIT_DEADLINE_UTC:
        st.error("⛔ Commit window is **CLOSED** (deadline: 21 Mar 2026 23:59:59 Paris).")
    else:
        remaining = COMMIT_DEADLINE_UTC - current
        h, rem = divmod(int(remaining.total_seconds()), 3600)
        m = rem // 60
        st.success(f"✅ Commit window is **OPEN** — {h}h {m}m remaining.")

    st.divider()

    uni_id = st.text_input("University ID", key="c_uni", placeholder="e.g. 12345678")
    number = st.number_input("Your guess (0–100)", min_value=0, max_value=100,
                              value=50, step=1, key="c_num")
    nonce  = st.text_input("Secret nonce", key="c_nonce", type="password",
                            placeholder="e.g. mysecretword42",
                            help="Keep this safe — you need the exact same value at reveal time.")

    if st.button("🔐 Compute Hash & Submit Commit", key="btn_commit"):
        if not uni_id.strip():
            st.error("University ID cannot be empty.")
        elif not nonce.strip():
            st.error("Nonce cannot be empty.")
        elif current > COMMIT_DEADLINE_UTC:
            st.error("Commit deadline has passed.")
        else:
            preimage    = f"{uni_id.strip()}|{int(number)}|{nonce.strip()}"
            commit_hash = sha256(preimage)

            st.info(f"**Preimage** (save this!)\n\n`{preimage}`")
            st.code(commit_hash, language="text")
            st.caption("⬆️ This is your SHA-256 commit hash.")

            with st.spinner("Submitting to ledger…"):
                try:
                    r = requests.post(
                        api,
                        json={"kind": "commit", "uni_id": uni_id.strip(), "commit": commit_hash},
                        timeout=15,
                    )
                    if r.status_code == 200:
                        st.success(f"✅ Commit recorded! Server: {r.text}")
                    else:
                        st.error(f"Server returned {r.status_code}: {r.text}")
                except requests.exceptions.RequestException as e:
                    st.error(f"Network error: {e}")
                    st.warning("Hash computed locally — note it down and retry when online.")

    with st.expander("ℹ️ What is a commit?"):
        st.markdown("""
- Your **commit hash** = `sha256(uni_id|number|nonce)`
- It hides your guess but proves you fixed it at this moment
- The **nonce** prevents brute-forcing (only 101 possible guesses without it)
- This mimics a **Bitcoin transaction**: your POST is a broadcast, the Sheet is the shared ledger
""")


# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — REVEAL
# ══════════════════════════════════════════════════════════════════════════════

with tab_reveal:
    st.subheader("Phase B — Reveal")
    st.write("Re-enter exactly what you committed. The server verifies the hash.")

    current = now_utc()
    if current < REVEAL_OPEN_UTC:
        wait = REVEAL_OPEN_UTC - current
        h, rem = divmod(int(wait.total_seconds()), 3600)
        m = rem // 60
        st.warning(f"⏳ Reveal window is **not open yet** — opens in {h}h {m}m (22 Mar 2026 00:00 Paris).")
    else:
        st.success("✅ Reveal window is **OPEN**.")

    st.divider()

    r_uni   = st.text_input("University ID", key="r_uni", placeholder="same as commit phase")
    r_num   = st.number_input("Your number (0–100)", min_value=0, max_value=100,
                               value=50, step=1, key="r_num")
    r_nonce = st.text_input("Your secret nonce", key="r_nonce", type="password",
                             placeholder="exactly as entered at commit")

    if st.button("📤 Submit Reveal", key="btn_reveal"):
        if not r_uni.strip():
            st.error("University ID cannot be empty.")
        elif not r_nonce.strip():
            st.error("Nonce cannot be empty.")
        elif current < REVEAL_OPEN_UTC:
            st.error("Reveal window is not open yet.")
        else:
            # Show the hash that will be checked
            check_hash = sha256(f"{r_uni.strip()}|{int(r_num)}|{r_nonce.strip()}")
            st.info("Hash that will be verified against your commit:")
            st.code(check_hash, language="text")

            with st.spinner("Submitting reveal to ledger…"):
                try:
                    r = requests.post(
                        api,
                        json={"kind": "reveal", "uni_id": r_uni.strip(),
                              "number": int(r_num), "nonce": r_nonce.strip()},
                        timeout=15,
                    )
                    if r.status_code == 200:
                        st.success(f"✅ Reveal submitted! Server: {r.text}")
                    else:
                        st.error(f"Server returned {r.status_code}: {r.text}")
                except requests.exceptions.RequestException as e:
                    st.error(f"Network error: {e}")

    with st.expander("ℹ️ How verification works"):
        st.markdown("""
The server will:
1. Recompute `sha256(uni_id|number|nonce)`
2. Find your latest commit on the ledger
3. Check the hashes match
4. Check number ∈ [0, 100]

If anything differs from your commit, the reveal is **rejected**.
""")


# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — CONSENSUS & RESULTS
# ══════════════════════════════════════════════════════════════════════════════

with tab_consensus:
    st.subheader("Phase C–D — Consensus & Results")
    st.write("Deterministic merge of commits and reveals. Anyone can run this and get the same answer.")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("⚙️ Run Consensus", key="btn_consensus"):
            st.session_state["run_consensus"] = True
    with col2:
        if st.button("🔄 Refresh Data", key="btn_refresh"):
            fetch_csv.clear()
            st.session_state["run_consensus"] = True

    if st.session_state.get("run_consensus"):

        with st.spinner("Fetching commits from ledger…"):
            try:
                commits = fetch_csv(api + "?table=commits")
                st.caption(f"Commits fetched: {len(commits)}")
            except Exception as e:
                st.error(f"Could not fetch commits: {e}")
                st.stop()

        with st.spinner("Fetching reveals from ledger…"):
            try:
                reveals = fetch_csv(api + "?table=reveals")
                st.caption(f"Reveals fetched: {len(reveals)}")
            except Exception as e:
                st.error(f"Could not fetch reveals: {e}")
                st.stop()

        if not commits:
            st.warning("No commits found on the ledger.")
            st.stop()
        if not reveals:
            st.warning("No reveals found on the ledger yet.")
            st.stop()

        # ── Step 1: latest reveal per student ──────────────────────────────
        latest_reveal: dict[str, dict] = {}
        for row in reveals:
            uid = row["uni_id"]
            if uid not in latest_reveal or row["timestamp_utc"] > latest_reveal[uid]["timestamp_utc"]:
                latest_reveal[uid] = row

        merged_commits = []
        merged_reveals = []
        leaderboard    = []

        for uid, rev in latest_reveal.items():
            rev_ts = rev["timestamp_utc"]

            # ── Step 2: latest commit before this reveal ───────────────────
            prior = [c for c in commits
                     if c["uni_id"] == uid and c["timestamp_utc"] <= rev_ts]
            if not prior:
                leaderboard.append({"uni_id": uid, "number": rev.get("number", ""),
                                    "status": "REJECTED", "reason": "No commit before reveal",
                                    "distance": ""})
                continue

            best_commit = max(prior, key=lambda c: c["timestamp_utc"])

            # ── Step 3: validate number ────────────────────────────────────
            try:
                number = int(rev["number"])
            except (ValueError, KeyError):
                leaderboard.append({"uni_id": uid, "number": "",
                                    "status": "REJECTED", "reason": "Invalid number",
                                    "distance": ""})
                continue

            if not (0 <= number <= 100):
                leaderboard.append({"uni_id": uid, "number": number,
                                    "status": "REJECTED",
                                    "reason": f"Number {number} out of range",
                                    "distance": ""})
                continue

            # ── Step 4: verify hash ────────────────────────────────────────
            nonce    = rev.get("nonce", "")
            computed = sha256(f"{uid}|{number}|{nonce}")
            stored   = best_commit.get("commit", "")

            if computed != stored:
                leaderboard.append({"uni_id": uid, "number": number,
                                    "status": "REJECTED",
                                    "reason": f"Hash mismatch ({computed[:10]}… ≠ {stored[:10]}…)",
                                    "distance": ""})
                continue

            # ── Accepted ───────────────────────────────────────────────────
            merged_commits.append({
                "uni_id": uid,
                "commit_timestamp_utc": best_commit["timestamp_utc"],
                "commit_hash": stored,
            })
            merged_reveals.append({
                "uni_id": uid,
                "reveal_timestamp_utc": rev["timestamp_utc"],
                "number": number,
                "nonce": nonce,
            })
            leaderboard.append({
                "uni_id": uid, "number": number,
                "status": "ACCEPTED", "reason": "Hash verified", "distance": None,
            })

        # ── Step 5: compute average, target, winners ──────────────────────
        accepted = [r for r in leaderboard if r["status"] == "ACCEPTED"]
        rejected = [r for r in leaderboard if r["status"] == "REJECTED"]

        st.divider()

        # Summary metrics
        col_a, col_b, col_c = st.columns(3)
        col_a.metric("Total reveals", len(latest_reveal))
        col_b.metric("✅ Accepted",   len(accepted))
        col_c.metric("❌ Rejected",   len(rejected))

        if not accepted:
            st.warning("No valid reveals yet — cannot compute results.")
        else:
            numbers = [int(r["number"]) for r in accepted]
            average = sum(numbers) / len(numbers)
            target  = (2 / 3) * average

            min_dist = None
            for row in accepted:
                row["distance"] = abs(int(row["number"]) - target)
                if min_dist is None or row["distance"] < min_dist:
                    min_dist = row["distance"]

            winners = []
            for row in accepted:
                if abs(row["distance"] - min_dist) < 1e-9:
                    row["status"] = "WINNER 🏆"
                    winners.append(row)

            # Sort leaderboard
            leaderboard.sort(key=lambda r: (
                0 if "WINNER" in str(r["status"]) else (1 if r["status"] == "ACCEPTED" else 2),
                r["distance"] if isinstance(r["distance"], float) else float("inf"),
            ))

            # ── Results banner ─────────────────────────────────────────────
            st.divider()
            st.subheader("📊 Results")

            col_x, col_y = st.columns(2)
            col_x.metric("Class average", f"{average:.4f}")
            col_y.metric("Target (⅔ × avg)", f"{target:.4f}")

            st.subheader("🏆 Winner(s)")
            for w in winners:
                st.success(
                    f"**ID {w['uni_id']}** — guessed **{w['number']}** "
                    f"(distance {w['distance']:.4f})"
                )

            # ── Full leaderboard ───────────────────────────────────────────
            st.subheader("Full Leaderboard")
            display = []
            for r in leaderboard:
                display.append({
                    "uni_id":   r["uni_id"],
                    "number":   r["number"],
                    "distance": f"{r['distance']:.4f}" if isinstance(r["distance"], float) else "",
                    "status":   r["status"],
                    "reason":   r["reason"],
                })
            st.dataframe(display, use_container_width=True, hide_index=True)

            # ── Downloads ─────────────────────────────────────────────────
            st.subheader("⬇️ Download Output Files")

            def to_csv_bytes(rows: list[dict], fields: list[str]) -> bytes:
                buf = io.StringIO()
                w = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore")
                w.writeheader()
                w.writerows(rows)
                return buf.getvalue().encode()

            col_d1, col_d2, col_d3, col_d4 = st.columns(4)

            with col_d1:
                st.download_button(
                    "merged_commits.csv",
                    to_csv_bytes(merged_commits,
                                 ["uni_id", "commit_timestamp_utc", "commit_hash"]),
                    "merged_commits.csv", "text/csv",
                )
            with col_d2:
                st.download_button(
                    "merged_reveals.csv",
                    to_csv_bytes(merged_reveals,
                                 ["uni_id", "reveal_timestamp_utc", "number", "nonce"]),
                    "merged_reveals.csv", "text/csv",
                )
            with col_d3:
                st.download_button(
                    "class_leaderboard.csv",
                    to_csv_bytes(display,
                                 ["uni_id", "number", "distance", "status", "reason"]),
                    "class_leaderboard.csv", "text/csv",
                )
            with col_d4:
                summary = (
                    "=" * 50 + "\n"
                    "RESULTS\n"
                    "=" * 50 + "\n"
                    f"Participants   : {len(accepted)}\n"
                    f"Average guess  : {average:.4f}\n"
                    f"Target (2/3)   : {target:.4f}\n"
                    f"Winner(s)      : {', '.join(w['uni_id'] for w in winners)}\n"
                    f"Winning number : {winners[0]['number']}  "
                    f"(distance {winners[0]['distance']:.4f})\n"
                    "=" * 50 + "\n"
                )
                st.download_button(
                    "class_results.txt",
                    summary.encode(),
                    "class_results.txt", "text/plain",
                )

        if rejected:
            with st.expander(f"❌ Rejected entries ({len(rejected)})"):
                st.dataframe(rejected, use_container_width=True, hide_index=True)

    with st.expander("ℹ️ Consensus rules"):
        st.markdown("""
**For each `uni_id` (deterministic, no discretion):**
1. Take the **latest reveal** by timestamp
2. Find the **latest commit** whose timestamp ≤ that reveal
3. **Accept** if `sha256(uid|number|nonce)` matches the commit hash AND number ∈ [0, 100]
4. Otherwise **reject** with a reason

**Result:** `average = mean(accepted numbers)` → `target = ⅔ × average` → winner = min distance to target.

_Anyone running this script gets the same outcome — no central authority needed._
""")
