"""
Connection checker for DegreeMap.

Run this before seed_db.py when the database is not cooperating. It answers one
question -- can this machine reach the database and log in? -- and tells you what
to do about whichever way it failed, instead of forty lines of traceback.

    cd Backend
    uv run python check_db.py

It never prints your password.
"""

from __future__ import annotations

import os
import re
import socket
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

ENV_FILE = Path(__file__).parent / ".env"


def load_database_url() -> str | None:
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    if not ENV_FILE.exists():
        print(f"No {ENV_FILE.name} file found in {ENV_FILE.parent}")
        print("Create it with one line:  DATABASE_URL=postgresql://...")
        return None
    for line in ENV_FILE.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line.startswith("DATABASE_URL"):
            value = line.split("=", 1)[1].strip().strip('"').strip("'")
            if not value:
                print("DATABASE_URL in .env is empty.")
                return None
            return value
    print("No DATABASE_URL line found in .env")
    return None


def masked(url: str) -> str:
    return re.sub(r"://([^:/@]+):([^@]+)@", r"://\1:••••••@", url)


def main() -> int:
    url = load_database_url()
    if not url:
        return 1

    print("DegreeMap connection check")
    print("=" * 50)
    print(f"Using: {masked(url)}")

    parts = urlparse(url)
    host, port = parts.hostname, parts.port or 5432
    user = unquote(parts.username or "")
    password = unquote(parts.password or "")

    if not host:
        print("\nFAIL: could not read a hostname out of that URL.")
        print("It should look like postgresql://user:password@host:5432/postgres")
        return 1

    print(f"Host:  {host}")
    print(f"Port:  {port}")
    print(f"User:  {user}")

    pooled = "pooler.supabase.com" in host
    print(f"Type:  {'session/transaction pooler' if pooled else 'DIRECT connection'}")

    # ---- 1. does the name resolve? -----------------------------------------
    print("\n[1/3] Looking up the hostname...")
    try:
        infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
        families = {("IPv6" if i[0] == socket.AF_INET6 else "IPv4") for i in infos}
        ipv6_only = families == {"IPv6"}
        print(f"      OK - resolves to {', '.join(sorted(families))}")
        if families == {"IPv6"}:
            print("      NOTE: IPv6 only. If step 2 fails, this is why -- most")
            print("      home and campus networks cannot reach an IPv6-only host.")
    except socket.gaierror as e:
        ipv6_only = False
        print(f"      FAILED - {e}")
        print("\nWHAT THIS MEANS")
        print("  The hostname does not exist as far as your computer is concerned.")
        print("  Nothing was tried; this is not a password problem.")
        print("\nTWO LIKELY CAUSES, in order of likelihood:")
        print("  1. The Supabase project is PAUSED. Free projects pause after a")
        print("     week of inactivity and their DNS record disappears. Open the")
        print("     Supabase dashboard -- if it says Paused, click Restore, wait")
        print("     a couple of minutes, then run this again.")
        if not pooled:
            print("  2. You are using the DIRECT connection string. On most projects")
            print("     that host is IPv6-only now. In the dashboard go to")
            print("     Connect (or Project Settings -> Database) and copy the")
            print("     SESSION POOLER string instead. Its host contains the word")
            print("     'pooler' and the username looks like postgres.<projectref>.")
        else:
            print("  2. A typo in the pooler hostname. Re-copy it from the dashboard.")
        return 1

    # ---- 2. can we open a socket? ------------------------------------------
    print(f"\n[2/3] Opening a connection to port {port}...")
    try:
        with socket.create_connection((host, port), timeout=10):
            print("      OK - the server is listening and reachable")
    except OSError as e:
        print(f"      FAILED - {e}")
        print("\nWHAT THIS MEANS")
        if ipv6_only and not pooled:
            print("  This host has an IPv6 address and no IPv4 one, and your")
            print("  network cannot reach IPv6. Nothing is broken -- you just")
            print("  cannot get there from here.")
            print("\n  FIX: use the SESSION POOLER string instead.")
            print("  Supabase dashboard -> Connect -> Session pooler.")
            print("  Its host contains 'pooler.supabase.com' and its username")
            print("  looks like postgres.<projectref>, not plain postgres.")
        elif ipv6_only:
            print("  IPv6-only host and no IPv6 on this network. Re-copy the")
            print("  pooler string from the dashboard.")
        else:
            print("  The name resolves but nothing answered. Either the project")
            print("  is paused, or your network blocks outbound connections on")
            print("  this port -- campus networks sometimes block 5432. Try the")
            print("  TRANSACTION pooler on port 6543 from the dashboard.")
        return 1

    # ---- 3. can we actually log in? ----------------------------------------
    print("\n[3/3] Logging in...")
    try:
        import psycopg2
    except ImportError:
        print("      SKIPPED - psycopg2 not installed. Run this with `uv run`.")
        return 1

    try:
        conn = psycopg2.connect(url, connect_timeout=15)
    except psycopg2.OperationalError as e:
        msg = str(e).strip()
        print(f"      FAILED - {msg.splitlines()[0]}")
        print("\nWHAT THIS MEANS")
        if "password authentication failed" in msg.lower():
            print("  Reached the server, wrong credentials.")
            print(f"  Username being sent: {user}")
            if pooled and "." not in user:
                print("  With the pooler the username must be postgres.<projectref>,")
                print("  not plain 'postgres'. That is almost certainly the problem.")
            if any(c in password for c in "@/#?:"):
                print("  Your password contains a character that has special meaning")
                print("  in a URL. Reset it to something alphanumeric -- far less")
                print("  fiddly than escaping it.")
        elif "role" in msg.lower() and "does not exist" in msg.lower():
            print(f"  Server reached, but it has no user called {user!r}.")
            if pooled and "." not in user:
                print("  With the pooler the username must be postgres.<projectref>.")
            else:
                print("  Re-copy the whole connection string from the dashboard;")
                print("  the username is part of it and is easy to mangle by hand.")
        elif "database" in msg.lower() and "does not exist" in msg.lower():
            print("  Server reached, but that database name is wrong.")
            print("  On Supabase the database is called 'postgres'.")
        else:
            print("  Reached the server but it refused the connection.")
        return 1

    with conn.cursor() as cur:
        cur.execute("select current_database(), current_user, version()")
        db, who, version = cur.fetchone()
        cur.execute("""
            select table_name from information_schema.tables
            where table_schema = 'public' order by table_name
        """)
        tables = [r[0] for r in cur.fetchall()]
        counts = {}
        for t in ("courses", "course_prerequisites", "programs"):
            if t in tables:
                cur.execute(f"select count(*) from {t}")
                counts[t] = cur.fetchone()[0]
    conn.close()

    print("      OK - connected and authenticated")
    print(f"\n{'=' * 50}")
    print("CONNECTION IS GOOD. You can run seed_db.py.")
    print(f"\n  database: {db}")
    print(f"  user:     {who}")
    print(f"  server:   {version.split(',')[0]}")
    print(f"  tables:   {len(tables)} in the public schema")
    for t, n in counts.items():
        print(f"    {t:22} {n:>7,} rows")
    if not tables:
        print("\n  No tables yet. seed_db.py creates them on its first run.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
