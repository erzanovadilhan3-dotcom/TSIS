import csv
import json
import os
from datetime import date, datetime

import psycopg2
import psycopg2.extras

from connect import get_connection


def _conn():
    return get_connection()


def _fmt_date(d):
    return d.isoformat() if d else ""


def _parse_date(s):
    s = (s or "").strip()
    if not s:
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        print(f"⚠ Invalid date '{s}', skipping")
        return None


def _print_contacts(rows):
    if not rows:
        print("(no contacts)")
        return

    for r in rows:
        phones = ", ".join(
            f"{p['phone']} [{p['type']}]" for p in r.get("phones", [])
        ) or "(no phones)"

        print(
            f"\n[{r['id']}] {r['name']}\n"
            f" Email: {r.get('email') or '-'}\n"
            f" Birthday: {_fmt_date(r.get('birthday')) or '-'}\n"
            f" Group: {r.get('group_name') or '-'}\n"
            f" Phones: {phones}"
        )


def _fetch_contacts_with_phones(conn, ids):
    if not ids:
        return []

    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("""
            SELECT c.id, c.name, c.email, c.birthday,
                   g.name AS group_name,
                   ph.phone, ph.type
            FROM contacts c
            LEFT JOIN groups g ON g.id = c.group_id
            LEFT JOIN phones ph ON ph.contact_id = c.id
            WHERE c.id = ANY(%s)    --ID= OR ID =
        """, (ids,))

        rows = cur.fetchall() #GIVES ALL STRINGS A KA FETCHONE CHOOSE ONE 

    contacts = {}
    for r in rows:
        cid = r["id"]
        if cid not in contacts:
            contacts[cid] = {
                "id": cid,
                "name": r["name"],
                "email": r["email"],
                "birthday": r["birthday"],
                "group_name": r["group_name"],
                "phones": []
            }

        if r["phone"]:
            contacts[cid]["phones"].append({
                "phone": r["phone"],
                "type": r["type"]
            })

    return list(contacts.values())


def init_schema():
    base = os.path.dirname(os.path.abspath(__file__)) #GIVES FOLDER WHERE FILE EXISTS
    with _conn() as conn:#FOR CONNECTION OPENS CONNECTION
        with conn.cursor() as cur:
            for f in ("schema.sql", "procedures.sql"):
                with open(os.path.join(base, f), encoding="utf-8") as file:#OPENS IN THE SAME FOLDER
                    cur.execute(file.read())
        conn.commit()
    print("Schema applied")


# --- SEARCH ---

def filter_by_group():
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, name FROM groups ORDER BY name")
            groups = cur.fetchall()

        if not groups:
            print("No groups")
            return

        for g in groups:
            print(g)

        choice = input("Group id or name: ").strip()

        with conn.cursor() as cur:
            if choice.isdigit():
                cur.execute("SELECT id FROM contacts WHERE group_id=%s", (choice,))
            else:
                cur.execute("""
                    SELECT c.id FROM contacts c -- ONLY THIS GIVES RESULT FOR FETCHALL
                    JOIN groups g ON g.id=c.group_id --THIS JUST QUERY TO JOIN TABLES
                    WHERE LOWER(g.name)=LOWER(%s)
                """, (choice,))
            ids = [r[0] for r in cur.fetchall()]

        _print_contacts(_fetch_contacts_with_phones(conn, ids))


def search_by_email():
    q = input("Email search: ").lower()
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM contacts WHERE LOWER(email) LIKE %s",
                (f"%{q}%",)
            )
            ids = [r[0] for r in cur.fetchall()]

        _print_contacts(_fetch_contacts_with_phones(conn, ids))


def sort_and_list():
    print("1 name | 2 birthday")
    order = {
        "1": "name",
        "2": "birthday NULLS LAST"
    }.get(input("> ").strip(), "name")

    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute(f"SELECT id FROM contacts ORDER BY {order}")
            ids = [r[0] for r in cur.fetchall()]

        _print_contacts(_fetch_contacts_with_phones(conn, ids))


def paginated_browse():
    page, size = 0, 5

    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM contacts")
            total = cur.fetchone()[0]

    pages = max(1, (total + size - 1)//size)

    while True:
        with _conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM get_contacts_paginated(%s,%s)", (size, page*size))
                rows = cur.fetchall()

        ids = [r[0] for r in rows]
        _print_contacts(_fetch_contacts_with_phones(conn, ids))

        cmd = input("n/p/q: ").lower()
        if cmd == "n" and page+1 < pages:
            page += 1
        elif cmd == "p" and page > 0:
            page -= 1
        elif cmd == "q":
            break


# --- IMPORT EXPORT ---

def export_to_json(path="contacts.json"):
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM contacts")
            ids = [r[0] for r in cur.fetchall()]

        data = _fetch_contacts_with_phones(conn, ids)

    for c in data:
        if isinstance(c.get("birthday"), date):
            c["birthday"] = c["birthday"].isoformat()

    json.dump(data, open(path, "w", encoding="utf-8"), indent=2)
    print("Exported")


def _upsert(conn, d):
    name = d.get("name")

    with conn.cursor() as cur:
        cur.execute(
            "SELECT id FROM contacts WHERE name=%s",
            (name,)
        )
        ex = cur.fetchone()

    if ex:
        return

    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO contacts(name,email,birthday) VALUES(%s,%s,%s) RETURNING id",
            (name, d.get("email"), _parse_date(d.get("birthday")))
        )
        cid = cur.fetchone()[0]

        phones = d.get("phones") or (
            [{"phone": d.get("phone"), "type": d.get("phone_type","mobile")}]
            if d.get("phone") else []
        )

        for p in phones:
            cur.execute(
                "INSERT INTO phones(contact_id,phone,type) VALUES(%s,%s,%s)",
                (cid, p["phone"], p.get("type","mobile"))
            )

    conn.commit()


def import_from_json(path="contacts.json"):
    data = json.load(open(path, encoding="utf-8"))
    with _conn() as conn:
        for d in data:
            _upsert(conn, d)


def import_from_csv(path="contacts.csv"):
    with _conn() as conn, open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            _upsert(conn, row)


# --- PROCEDURES ---

def call_add_phone():
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("CALL add_phone(%s,%s,%s)", (
                input("name: "), input("phone: "), input("type: ")
            ))
        conn.commit()


def call_move_to_group():
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("CALL move_to_group(%s,%s)", (
                input("name: "), input("group: ")
            ))
        conn.commit()


def call_search():
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM search_contacts(%s)", (input("search: "),))
            ids = [r[0] for r in cur.fetchall()]

        _print_contacts(_fetch_contacts_with_phones(conn, ids))


# --- MENU ---

def main():

    actions = {
        "0": init_schema,
        "1": filter_by_group,
        "2": search_by_email,
        "3": sort_and_list,
        "4": paginated_browse,
        "5": export_to_json,
        "6": import_from_json,
        "7": import_from_csv,
        "8": call_add_phone,
        "9": call_move_to_group,
        "10": call_search
    }

    while True:
        print("\n1 group | 2 email | 3 sort | 4 pages")
        print("5 export | 6 json | 7 csv")
        print("8 add phone | 9 move | 10 search | q exit")

        c = input("> ")
        if c == "q":
            break
        if c in actions:
            try:
                actions[c]()
            except Exception as e:
                print("Error:", e)


if __name__ == "__main__":
    main()