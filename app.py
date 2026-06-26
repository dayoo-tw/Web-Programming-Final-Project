from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import hashlib
import json
import sqlite3


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "consultlink.db"


def dict_rows(cursor):
    columns = [column[0] for column in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def connect():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db(force=False):
    DATA_DIR.mkdir(exist_ok=True)
    if DB_PATH.exists() and not force:
        return

    with sqlite3.connect(DB_PATH) as connection:
        connection.executescript((BASE_DIR / "schema.sql").read_text(encoding="utf-8"))
        connection.executescript((BASE_DIR / "seed.sql").read_text(encoding="utf-8"))


def json_response(handler, status, payload):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def read_json(handler):
    length = int(handler.headers.get("Content-Length", "0"))
    if length == 0:
        return {}
    raw = handler.rfile.read(length).decode("utf-8")
    return json.loads(raw)


def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def login(payload):
    email = payload.get("email", "").strip().lower()
    password = payload.get("password", "")
    role = payload.get("role", "").strip()

    if not email or not password or not role:
        return 400, {"error": "請輸入帳號、密碼與登入角色"}

    with connect() as connection:
        user = connection.execute(
            """
            SELECT id, name, email, role, status
            FROM users
            WHERE lower(email) = ? AND password_hash = ? AND role = ? AND status = 'active'
            """,
            (email, hash_password(password), role),
        ).fetchone()

        if not user:
            connection.execute(
                "INSERT INTO system_logs (actor, action, detail) VALUES (?, 'login_failed', ?)",
                (email or "unknown", f"role={role}"),
            )
            connection.commit()
            return 401, {"error": "帳號、密碼或角色不正確"}

        connection.execute(
            "INSERT INTO system_logs (actor, action, detail) VALUES (?, 'login_success', ?)",
            (user["email"], f"role={user['role']}"),
        )
        connection.commit()

        user_payload = dict(user)
        return 200, {"user": user_payload}


def consultant_list(query_params):
    keyword = query_params.get("q", [""])[0].strip().lower()
    category = query_params.get("category", [""])[0].strip()

    sql = """
        SELECT
            consultants.id,
            users.name,
            users.email,
            consultants.title,
            consultants.category,
            consultants.expertise,
            consultants.bio,
            consultants.hourly_rate,
            consultants.rating,
            consultants.completed_cases,
            consultants.approval_status
        FROM consultants
        JOIN users ON users.id = consultants.user_id
        WHERE consultants.approval_status = 'approved'
    """
    params = []

    if keyword:
        sql += """
            AND (
                lower(users.name) LIKE ?
                OR lower(consultants.title) LIKE ?
                OR lower(consultants.category) LIKE ?
                OR lower(consultants.expertise) LIKE ?
                OR lower(consultants.bio) LIKE ?
            )
        """
        params.extend([f"%{keyword}%"] * 5)

    if category:
        sql += " AND consultants.category = ?"
        params.append(category)

    sql += " ORDER BY consultants.rating DESC, consultants.completed_cases DESC"

    with connect() as connection:
        cursor = connection.execute(sql, params)
        return dict_rows(cursor)


def ai_match(payload):
    need = payload.get("need", "").strip().lower()
    consultants = consultant_list({})
    keywords = {
        "商業策略": ["商業", "策略", "新創", "募資", "市場", "定位", "企劃", "營運"],
        "財務規劃": ["財務", "現金", "成本", "預算", "報表", "利潤", "會計"],
        "行銷品牌": ["行銷", "品牌", "社群", "廣告", "內容", "會員", "曝光"],
        "數位轉型": ["系統", "數位", "ai", "自動化", "資料", "crm", "工具", "流程"],
    }

    ranked = []
    for consultant in consultants:
        score = 50 + consultant["rating"] * 8 + min(consultant["completed_cases"], 60) * 0.25
        matched_terms = []
        for term in keywords.get(consultant["category"], []):
            if term in need:
                score += 12
                matched_terms.append(term)
        if consultant["category"].lower() in need:
            score += 18
        consultant["match_score"] = min(round(score), 99)
        consultant["match_reason"] = "、".join(matched_terms[:4]) or "依評分、完成案件數與領域相似度推薦"
        ranked.append(consultant)

    ranked.sort(key=lambda item: item["match_score"], reverse=True)
    return ranked[:3]


def create_booking(payload):
    required = ["client_email", "consultant_id", "topic", "meeting_type", "scheduled_at", "duration_minutes"]
    missing = [field for field in required if not payload.get(field)]
    if missing:
        return 400, {"error": f"缺少欄位：{', '.join(missing)}"}

    with connect() as connection:
        client = connection.execute(
            "SELECT id, email FROM users WHERE email = ? AND role = 'client'",
            (payload["client_email"],),
        ).fetchone()
        consultant = connection.execute(
            "SELECT id, hourly_rate FROM consultants WHERE id = ? AND approval_status = 'approved'",
            (payload["consultant_id"],),
        ).fetchone()

        if not client or not consultant:
            return 404, {"error": "找不到客戶或顧問"}

        duration = int(payload["duration_minutes"])
        amount = round(consultant["hourly_rate"] * duration / 60)
        cursor = connection.execute(
            """
            INSERT INTO bookings
            (client_id, consultant_id, topic, meeting_type, scheduled_at, duration_minutes, amount, payment_status, booking_status)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'paid', 'confirmed')
            """,
            (
                client["id"],
                consultant["id"],
                payload["topic"],
                payload["meeting_type"],
                payload["scheduled_at"],
                duration,
                amount,
            ),
        )
        connection.execute(
            """
            INSERT INTO email_jobs (recipient_email, subject, body, scheduled_for, status)
            VALUES (?, '預約確認通知', '系統已完成付款並建立諮詢預約。', datetime('now', '+1 minute'), 'queued')
            """,
            (client["email"],),
        )
        connection.execute(
            "INSERT INTO system_logs (actor, action, detail) VALUES (?, 'create_booking', ?)",
            (client["email"], f"建立 booking_id={cursor.lastrowid}"),
        )
        connection.commit()

        return 201, {"booking_id": cursor.lastrowid, "amount": amount, "status": "confirmed"}


def admin_stats():
    with connect() as connection:
        stats = connection.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM users) AS users_count,
                (SELECT COUNT(*) FROM consultants WHERE approval_status = 'approved') AS consultants_count,
                (SELECT COUNT(*) FROM bookings) AS bookings_count,
                (SELECT COALESCE(SUM(amount), 0) FROM bookings WHERE payment_status = 'paid') AS paid_revenue,
                (SELECT COUNT(*) FROM email_jobs WHERE status = 'queued') AS queued_emails
            """
        ).fetchone()
        recent_bookings = dict_rows(
            connection.execute(
                """
                SELECT bookings.id, users.name AS client_name, cusers.name AS consultant_name,
                       bookings.topic, bookings.amount, bookings.payment_status, bookings.booking_status
                FROM bookings
                JOIN users ON users.id = bookings.client_id
                JOIN consultants ON consultants.id = bookings.consultant_id
                JOIN users cusers ON cusers.id = consultants.user_id
                ORDER BY bookings.created_at DESC
                LIMIT 6
                """
            )
        )
        return {**dict(stats), "recent_bookings": recent_bookings}


def consultant_dashboard(consultant_id):
    with connect() as connection:
        profile = connection.execute(
            """
            SELECT consultants.id, users.name, consultants.title, consultants.rating,
                   consultants.completed_cases, consultants.hourly_rate
            FROM consultants
            JOIN users ON users.id = consultants.user_id
            WHERE consultants.id = ?
            """,
            (consultant_id,),
        ).fetchone()
        if not profile:
            return 404, {"error": "找不到顧問"}

        bookings = dict_rows(
            connection.execute(
                """
                SELECT bookings.id, users.name AS client_name, bookings.topic, bookings.scheduled_at,
                       bookings.duration_minutes, bookings.amount, bookings.booking_status
                FROM bookings
                JOIN users ON users.id = bookings.client_id
                WHERE bookings.consultant_id = ?
                ORDER BY bookings.scheduled_at
                """,
                (consultant_id,),
            )
        )
        paid_revenue = sum(item["amount"] for item in bookings)
        return 200, {"profile": dict(profile), "bookings": bookings, "paid_revenue": paid_revenue}


def site_search(query):
    keyword = f"%{query.lower()}%"
    with connect() as connection:
        consultants = dict_rows(
            connection.execute(
                """
                SELECT 'consultant' AS type, users.name AS title, consultants.bio AS description
                FROM consultants
                JOIN users ON users.id = consultants.user_id
                WHERE lower(users.name) LIKE ? OR lower(consultants.bio) LIKE ? OR lower(consultants.expertise) LIKE ?
                LIMIT 8
                """,
                (keyword, keyword, keyword),
            )
        )
        bookings = dict_rows(
            connection.execute(
                """
                SELECT 'booking' AS type, topic AS title, scheduled_at || ' / ' || booking_status AS description
                FROM bookings
                WHERE lower(topic) LIKE ?
                LIMIT 8
                """,
                (keyword,),
            )
        )
        return consultants + bookings


class ConsultLinkHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BASE_DIR), **kwargs)

    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        if parsed.path == "/api/health":
            json_response(self, 200, {"status": "ok", "database": str(DB_PATH.name)})
        elif parsed.path == "/api/consultants":
            json_response(self, 200, {"consultants": consultant_list(params)})
        elif parsed.path == "/api/admin/stats":
            json_response(self, 200, admin_stats())
        elif parsed.path == "/api/admin/users":
            with connect() as connection:
                users = dict_rows(connection.execute("SELECT id, name, email, role, status, created_at FROM users ORDER BY id"))
            json_response(self, 200, {"users": users})
        elif parsed.path == "/api/admin/email-jobs":
            with connect() as connection:
                jobs = dict_rows(connection.execute("SELECT * FROM email_jobs ORDER BY scheduled_for DESC"))
            json_response(self, 200, {"email_jobs": jobs})
        elif parsed.path == "/api/search":
            json_response(self, 200, {"results": site_search(params.get("q", [""])[0])})
        elif parsed.path.startswith("/api/consultant-dashboard/"):
            consultant_id = int(parsed.path.rsplit("/", 1)[-1])
            status, payload = consultant_dashboard(consultant_id)
            json_response(self, status, payload)
        else:
            if parsed.path == "/":
                self.path = "/index.html"
            super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        payload = read_json(self)

        if parsed.path == "/api/ai-match":
            json_response(self, 200, {"matches": ai_match(payload)})
        elif parsed.path == "/api/login":
            status, response = login(payload)
            json_response(self, status, response)
        elif parsed.path == "/api/bookings":
            status, response = create_booking(payload)
            json_response(self, status, response)
        elif parsed.path == "/api/reset-demo":
            init_db(force=True)
            json_response(self, 200, {"status": "database reset"})
        else:
            json_response(self, 404, {"error": "API not found"})


if __name__ == "__main__":
    init_db()
    server = ThreadingHTTPServer(("127.0.0.1", 8000), ConsultLinkHandler)
    print("ConsultLink running at http://127.0.0.1:8000")
    print(f"SQLite database: {DB_PATH}")
    server.serve_forever()
