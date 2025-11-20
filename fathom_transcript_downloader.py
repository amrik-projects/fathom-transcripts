#!/usr/bin/env python3
"""
Fathom Transcript Exporter

Interactive tool that:
- Retrieves meetings from Fathom's External API within a date range.
- Shows attendees ordered by frequency.
- Lets you filter meetings by attendee email addresses.
- Saves individual transcript files: "[Fathom meeting name] + [date].txt".
- Optionally creates a combined transcript file.

Dependencies:
    pip install requests keyring
"""

import json
import os
import sys
from pathlib import Path
from collections import Counter
from datetime import datetime, date
from getpass import getpass

import requests
import keyring

API_BASE_URL = "https://api.fathom.ai/external/v1"
MEETINGS_ENDPOINT = f"{API_BASE_URL}/meetings"

CONFIG_PATH = Path.home() / ".fathom_transcript_exporter.json"
KEYRING_SERVICE = "fathom_transcript_exporter"
KEYRING_USERNAME = "default"


# ----------------------------
# Config & API key management
# ----------------------------

def load_config() -> dict:
    if CONFIG_PATH.exists():
        try:
            with CONFIG_PATH.open("r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"Warning: failed to read config file {CONFIG_PATH}: {e}")
            return {}
    return {}


def save_config(cfg: dict) -> None:
    try:
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with CONFIG_PATH.open("w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    except Exception as e:
        print(f"Warning: failed to write config file {CONFIG_PATH}: {e}")


def ensure_output_dir(cfg: dict) -> Path:
    existing = cfg.get("output_dir")
    if existing:
        p = Path(os.path.expanduser(existing)).resolve()
        if not p.exists():
            print(f"Configured output directory does not exist: {p}")
        elif not p.is_dir():
            print(f"Configured output path is not a directory: {p}")
        else:
            return p

    # Prompt for new output directory
    default_dir = Path.cwd() / "fathom_transcripts"
    default_str = str(default_dir)

    while True:
        user_input = input(
            f"Enter folder path where transcripts should be saved "
            f"(default: {default_str}): "
        ).strip()
        if not user_input:
            chosen = default_dir
        else:
            chosen = Path(os.path.expanduser(user_input)).resolve()

        try:
            chosen.mkdir(parents=True, exist_ok=True)
            break
        except Exception as e:
            print(f"Error creating directory '{chosen}': {e}")
            print("Please try again.")

    cfg["output_dir"] = str(chosen)
    save_config(cfg)
    return chosen


def get_api_key() -> str:
    key = keyring.get_password(KEYRING_SERVICE, KEYRING_USERNAME)
    if key:
        return key

    print("No Fathom API key found in keychain.")
    print("You can create an API key in your Fathom User Settings (API Access).")
    while True:
        key = getpass("Enter your Fathom API key (input hidden): ").strip()
        if key:
            break
        print("API key cannot be empty.")

    store_resp = input("Store this API key in your OS keychain for future use? [Y/n]: ").strip().lower()
    if store_resp in ("", "y", "yes"):
        try:
            keyring.set_password(KEYRING_SERVICE, KEYRING_USERNAME, key)
            print("API key stored in keychain.")
        except Exception as e:
            print(f"Warning: failed to store API key in keychain: {e}")

    return key


# ----------------------------
# Date handling
# ----------------------------

def prompt_date(label: str) -> date | None:
    """
    Prompt for a YYYY-MM-DD date. Returns a date or None if left blank.
    """
    while True:
        s = input(f"{label} (YYYY-MM-DD, leave blank for none): ").strip()
        if not s:
            return None
        try:
            return datetime.strptime(s, "%Y-%m-%d").date()
        except ValueError:
            print("Invalid date format. Please use YYYY-MM-DD.")


def date_to_iso_utc(d: date, end_of_day: bool = False) -> str:
    """
    Convert date to an ISO 8601 UTC string, using 00:00:00Z or 23:59:59Z.
    """
    if end_of_day:
        return f"{d.isoformat()}T23:59:59Z"
    else:
        return f"{d.isoformat()}T00:00:00Z"


# ----------------------------
# Fathom API calls
# ----------------------------

def fetch_meetings(api_key: str, created_after: str | None, created_before: str | None) -> list[dict]:
    """
    Fetch all meetings from Fathom within optional created_at bounds,
    with transcripts included.
    Handles pagination via next_cursor.
    """
    params: dict[str, str] = {
        "include_transcript": "true",
    }
    if created_after:
        params["created_after"] = created_after
    if created_before:
        params["created_before"] = created_before

    headers = {"X-Api-Key": api_key}

    all_items: list[dict] = []
    cursor: str | None = None

    while True:
        if cursor:
            params["cursor"] = cursor

        try:
            resp = requests.get(
                MEETINGS_ENDPOINT,
                headers=headers,
                params=params,
                timeout=30,
            )
        except requests.RequestException as e:
            print(f"Network error calling Fathom API: {e}")
            sys.exit(1)

        if resp.status_code != 200:
            print(f"Fathom API error: HTTP {resp.status_code}")
            try:
                print(resp.json())
            except Exception:
                print(resp.text)
            sys.exit(1)

        try:
            data = resp.json()
        except Exception as e:
            print(f"Failed to parse JSON from Fathom response: {e}")
            sys.exit(1)

        items = data.get("items", [])
        all_items.extend(items)

        cursor = data.get("next_cursor")
        if not cursor:
            break

    return all_items


# ----------------------------
# Attendee analysis & filtering
# ----------------------------

def collect_attendee_stats(meetings: list[dict]) -> tuple[Counter, dict]:
    """
    Return (Counter(email -> count), email_to_name).
    Attendees include calendar_invitees and recorded_by.
    """
    counts: Counter = Counter()
    email_to_name: dict[str, str] = {}

    for m in meetings:
        recorded_by = m.get("recorded_by") or {}
        rb_email = (recorded_by.get("email") or "").strip()
        rb_name = (recorded_by.get("name") or "").strip()
        if rb_email:
            key = rb_email.lower()
            counts[key] += 1
            if key not in email_to_name or not email_to_name[key]:
                email_to_name[key] = rb_name

        for inv in m.get("calendar_invitees", []) or []:
            email = (inv.get("email") or "").strip()
            name = (inv.get("name") or "").strip()
            if email:
                key = email.lower()
                counts[key] += 1
                if key not in email_to_name or not email_to_name[key]:
                    email_to_name[key] = name

    return counts, email_to_name


def print_attendee_stats(counts: Counter, email_to_name: dict) -> None:
    if not counts:
        print("No attendees found in the selected date range.")
        return

    print("\nAttendees (least to most frequent in this date range):\n")
    for email, cnt in sorted(counts.items(), key=lambda kv: (kv[1], kv[0])):
        name = email_to_name.get(email, "")
        label = f"{name} " if name else ""
        print(f"  {cnt:3d}  {email}   {label}")


def get_meeting_attendees(meeting: dict) -> set[str]:
    """
    Return a set of all attendee emails (lowercased) for a meeting.
    Includes calendar_invitees and recorded_by.
    """
    attendees: set[str] = set()

    recorded_by = meeting.get("recorded_by") or {}
    rb_email = (recorded_by.get("email") or "").strip()
    if rb_email:
        attendees.add(rb_email.lower())

    for inv in meeting.get("calendar_invitees", []) or []:
        email = (inv.get("email") or "").strip()
        if email:
            attendees.add(email.lower())

    return attendees


def filter_meetings_by_attendees(
    meetings: list[dict],
    email_filter: set[str],
    exclude_others: bool,
) -> list[dict]:
    """
    Filter meetings by attendee emails.

    - If email_filter is empty: return all meetings.
    - Otherwise:
        - Require all emails in email_filter to be present in the meeting.
        - If exclude_others: meeting attendees must be a subset of email_filter (no extras).
    """
    if not email_filter:
        return meetings

    filtered: list[dict] = []
    for m in meetings:
        attendees = get_meeting_attendees(m)
        if not email_filter.issubset(attendees):
            continue
        if exclude_others and not attendees.issubset(email_filter):
            continue
        filtered.append(m)
    return filtered


# ----------------------------
# File naming & writing
# ----------------------------

def sanitize_filename_component(s: str) -> str:
    s = s.strip()
    if not s:
        return "untitled"
    bad_chars = '<>:"/\\|?*'
    out = []
    for ch in s:
        if ch in bad_chars or ord(ch) < 32:
            out.append("_")
        else:
            out.append(ch)
    cleaned = "".join(out).strip()
    return cleaned or "untitled"


def extract_meeting_name(meeting: dict) -> str:
    name = (
        meeting.get("meeting_title")
        or meeting.get("title")
        or f"meeting_{meeting.get('recording_id', 'unknown')}"
    )
    return str(name)


def extract_meeting_date_str(meeting: dict) -> str:
    # Prefer recording_start_time, fallback to created_at.
    ts = (
        meeting.get("recording_start_time")
        or meeting.get("created_at")
        or ""
    )
    if isinstance(ts, str) and len(ts) >= 10:
        # ISO 8601, date is first 10 chars.
        return ts[:10]
    return "unknown_date"


def ensure_unique_path(base_dir: Path, filename: str) -> Path:
    """
    If base_dir/filename exists, append _1, _2, etc. before the extension.
    """
    p = base_dir / filename
    if not p.exists():
        return p

    stem = p.stem
    suffix = p.suffix
    counter = 1
    while True:
        candidate = base_dir / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def write_transcript_file(base_dir: Path, meeting: dict) -> Path | None:
    transcript = meeting.get("transcript") or []
    if not transcript:
        # No transcript available
        return None

    meeting_name = extract_meeting_name(meeting)
    meeting_date = extract_meeting_date_str(meeting)

    safe_name = sanitize_filename_component(meeting_name)
    safe_date = sanitize_filename_component(meeting_date)

    filename = f"{safe_name} + {safe_date}.txt"
    path = ensure_unique_path(base_dir, filename)

    url = meeting.get("url") or meeting.get("share_url") or ""

    lines: list[str] = []
    lines.append(f"Meeting: {meeting_name}")
    lines.append(f"Date: {meeting_date}")
    if url:
        lines.append(f"URL: {url}")
    lines.append("")  # blank line

    for entry in transcript:
        speaker = entry.get("speaker") or {}
        display_name = (
            speaker.get("display_name")
            or speaker.get("matched_calendar_invitee_email")
            or "Unknown speaker"
        )
        text = entry.get("text") or ""
        timestamp = entry.get("timestamp") or ""

        if timestamp:
            lines.append(f"[{timestamp}] {display_name}: {text}")
        else:
            lines.append(f"{display_name}: {text}")

    content = "\n".join(lines)

    try:
        with path.open("w", encoding="utf-8") as f:
            f.write(content)
    except Exception as e:
        print(f"Error writing transcript file '{path}': {e}")
        return None

    return path


def sort_key_for_meeting(meeting: dict) -> str:
    # Sort lexicographically by ISO-ish timestamp.
    return (
        meeting.get("recording_start_time")
        or meeting.get("created_at")
        or ""
    )


def maybe_write_combined_file(
    output_dir: Path,
    saved: list[tuple[dict, Path]],
) -> None:
    if not saved:
        print("No transcripts were saved; skipping combined file.")
        return

    resp = input(
        "\nWould you like to generate a single combined transcript file as well? [y/N]: "
    ).strip().lower()
    if resp not in ("y", "yes"):
        return

    default_name = "combined_transcripts.txt"
    user_input = input(
        f"Enter filename for combined transcript (default: {default_name}): "
    ).strip()
    if not user_input:
        combined_name = default_name
    else:
        combined_name = sanitize_filename_component(user_input)
        if not combined_name.lower().endswith(".txt"):
            combined_name += ".txt"

    combined_path = ensure_unique_path(output_dir, combined_name)

    # Sort meetings chronologically.
    saved_sorted = sorted(saved, key=lambda tup: sort_key_for_meeting(tup[0]))

    lines: list[str] = []
    for meeting, path in saved_sorted:
        meeting_name = extract_meeting_name(meeting)
        meeting_date = extract_meeting_date_str(meeting)
        header = f"===== Meeting: {meeting_name} — {meeting_date} ====="
        lines.append(header)
        url = meeting.get("url") or meeting.get("share_url") or ""
        if url:
            lines.append(f"URL: {url}")
        lines.append("")  # blank line after header

        try:
            with path.open("r", encoding="utf-8") as f:
                content = f.read().splitlines()
        except Exception as e:
            print(f"Warning: failed to read individual file '{path}' for combined output: {e}")
            continue

        lines.extend(content)
        lines.append("")  # blank line between meetings

    try:
        with combined_path.open("w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        print(f"Combined transcript written to: {combined_path}")
    except Exception as e:
        print(f"Error writing combined transcript file '{combined_path}': {e}")


# ----------------------------
# Main CLI flow
# ----------------------------

def main() -> None:
    config = load_config()
    api_key = get_api_key()
    output_dir = ensure_output_dir(config)

    print("\n=== Fathom Transcript Exporter ===\n")

    # Date range
    start_date = prompt_date("Start date")
    end_date = prompt_date("End date")

    if start_date and end_date and end_date < start_date:
        print("End date cannot be before start date.")
        sys.exit(1)

    created_after_iso = date_to_iso_utc(start_date, end_of_day=False) if start_date else None
    created_before_iso = date_to_iso_utc(end_date, end_of_day=True) if end_date else None

    print("\nFetching meetings from Fathom...")
    meetings = fetch_meetings(api_key, created_after_iso, created_before_iso)
    print(f"Fetched {len(meetings)} meetings in the selected range.")

    if not meetings:
        print("No meetings found. Exiting.")
        return

    # Attendee analysis
    counts, email_to_name = collect_attendee_stats(meetings)
    print_attendee_stats(counts, email_to_name)

    # Attendee filter
    raw_emails = input(
        "\nEnter one or more attendee email addresses to filter by "
        "(comma-separated, leave blank for no filter): "
    ).strip()

    if raw_emails:
        email_filter = {
            e.strip().lower() for e in raw_emails.split(",") if e.strip()
        }
    else:
        email_filter = set()

    exclude_others = False
    if email_filter:
        resp = input(
            "Exclude meetings that include attendees NOT in this list? [y/N]: "
        ).strip().lower()
        exclude_others = resp in ("y", "yes")

    filtered_meetings = filter_meetings_by_attendees(meetings, email_filter, exclude_others)
    print(f"\nMeetings after attendee filter: {len(filtered_meetings)}")

    if not filtered_meetings:
        print("No meetings match the attendee filter. Exiting.")
        return

    # Save transcripts
    saved: list[tuple[dict, Path]] = []
    print(f"\nSaving transcripts to: {output_dir}\n")

    for m in sorted(filtered_meetings, key=sort_key_for_meeting):
        path = write_transcript_file(output_dir, m)
        if path is None:
            meeting_name = extract_meeting_name(m)
            print(f"- Skipped (no transcript): {meeting_name}")
        else:
            meeting_name = extract_meeting_name(m)
            print(f"- Saved: {meeting_name} -> {path.name}")
            saved.append((m, path))

    print(f"\nFinished saving {len(saved)} transcript file(s).")

    # Combined file option
    maybe_write_combined_file(output_dir, saved)


if __name__ == "__main__":
    main()