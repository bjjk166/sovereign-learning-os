import sqlite3
import os
import json
from datetime import date, datetime, timedelta
import sys

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'sovereign.db')

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# ── REST DAY MANAGEMENT ──────────────────────────────────────────────────
def get_rest_days():
    """Get configured rest days from settings table"""
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT value FROM settings WHERE key='rest_days'"
        ).fetchone()
        conn.close()
        if row:
            return json.loads(row[0])
        return ["Friday"]  # default
    except:
        conn.close()
        return ["Friday"]

def set_rest_day(days: list):
    conn = get_conn()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS settings
                 (key TEXT PRIMARY KEY, value TEXT)''')
    c.execute("INSERT OR REPLACE INTO settings (key,value) VALUES (?,?)",
              ("rest_days", json.dumps(days)))
    conn.commit()
    conn.close()

def is_rest_day(check_date=None):
    if check_date is None:
        check_date = date.today()
    rest_days = get_rest_days()
    day_name = check_date.strftime("%A")  # Monday, Tuesday...
    return day_name in rest_days

def get_active_days_this_week():
    """Return number of non-rest days in current week"""
    rest_days = get_rest_days()
    all_days = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    return [d for d in all_days if d not in rest_days]

# ── STREAK CALCULATION (rest-day aware) ──────────────────────────────────
def calculate_streak():
    """
    Count consecutive active days with ✅ session,
    skipping configured rest days.
    """
    conn = get_conn()
    dates_with_sessions = set(
        row[0] for row in conn.execute(
            "SELECT DISTINCT date FROM sessions WHERE status='✅'"
        ).fetchall()
    )
    conn.close()

    streak = 0
    check = date.today()

    # If today is a rest day, start checking from yesterday
    if is_rest_day(check):
        check = check - timedelta(days=1)

    for _ in range(365):  # max 1 year lookback
        if is_rest_day(check):
            check = check - timedelta(days=1)
            continue  # skip rest days — don't break streak
        if str(check) in dates_with_sessions:
            streak += 1
            check = check - timedelta(days=1)
        else:
            break  # streak broken

    return streak

# ── ORACLE ENGINE ────────────────────────────────────────────────────────
def get_oracle_message(sessions: list, srs_overdue: int, srs_due: int):
    """
    Rule-based Oracle that gives ONE clear actionable decision.
    Based on: Sweller Cognitive Load + Ebbinghaus + Krashen + Fogg
    """
    today_str = str(date.today())

    # Rule 0: Rest day
    if is_rest_day():
        rest_days = get_rest_days()
        return {
            "emoji": "🌿",
            "color": "green",
            "message": f"Today is your rest day ({', '.join(rest_days)}). Rest is part of the system — Ebbinghaus: memory consolidates during rest. Come back tomorrow.",
            "action": "No study required today"
        }

    # Get last session energy
    last_energy = 5
    if sessions:
        for s in sessions:
            if s.get('energy') and s['energy'] > 0:
                last_energy = s['energy']
                break

    # Rule 1: Energy gate (Sweller Cognitive Load Theory)
    if last_energy <= 3:
        return {
            "emoji": "🔋",
            "color": "orange",
            "message": f"Last logged energy: {last_energy}/10. Cognitive Load Theory (Sweller, 1988): complex learning fails under mental fatigue. DO NOT start Hard content.",
            "action": "MVS Mode: Review 5 words you already know + check SRS due items only"
        }

    # Rule 2: SRS overdue (Ebbinghaus Forgetting Curve)
    if srs_overdue >= 3:
        return {
            "emoji": "🚨",
            "color": "red",
            "message": f"{srs_overdue} reviews are OVERDUE. Ebbinghaus (1885): forgetting is exponential — every hour you delay costs more re-learning time.",
            "action": "Open Neural SRS page NOW — clear overdue before any new content"
        }

    if srs_due > 0:
        return {
            "emoji": "⏰",
            "color": "orange",
            "message": f"{srs_due} reviews are due today. Spaced Repetition works only if timing is respected.",
            "action": f"Start with SRS reviews ({srs_due} items), then continue your planned session"
        }

    # Rule 3: Output balance (Krashen + Swain)
    if sessions:
        recent_20 = sessions[:20]
        output_count = sum(1 for s in recent_20 if s.get('io_type') == 'Output')
        output_pct = output_count / max(len(recent_20), 1)
        if output_pct < 0.35:
            return {
                "emoji": "🚀",
                "color": "blue",
                "message": f"Output is only {output_pct:.0%} of your last {len(recent_20)} sessions. Swain's Output Hypothesis: production forces noticing gaps. Target: ≥40%.",
                "action": "Next session MUST be Speaking (voice note) or Writing (paragraph)"
            }

    # Rule 4: Weak skill detection (Ericsson Deliberate Practice)
    if sessions:
        skills_recent = {}
        cutoff = str(date.today() - timedelta(days=14))
        for s in sessions:
            if s.get('date', '') >= cutoff and s.get('skill'):
                skills_recent[s['skill']] = skills_recent.get(s['skill'], 0) + 1

        all_skills = ["Pronunciation","Grammar","Vocabulary","Listening","Speaking","Reading","Writing","Accuracy"]
        missing = [sk for sk in all_skills if skills_recent.get(sk, 0) == 0]
        if missing:
            return {
                "emoji": "⚠️",
                "color": "orange",
                "message": f"Skills absent for 14+ days: {', '.join(missing[:3])}. Ericsson (1993): deliberate practice requires targeting weak areas specifically.",
                "action": f"Schedule a session for: {missing[0]} this week"
            }

    # Rule 5: All good
    streak = calculate_streak()
    return {
        "emoji": "✅",
        "color": "green",
        "message": f"You are on track. Current streak: {streak} active days. Keep going.",
        "action": "Continue your planned session — focus on quality over duration"
    }

# ── ADAPTIVE DIFFICULTY (ML-ready, rule-based fallback) ──────────────────
def predict_difficulty(sessions: list):
    """
    Phase 1 (< 20 sessions): rule-based
    Phase 2 (≥ 20 sessions): Logistic Regression via scikit-learn
    Returns: recommended complexity for next session
    """
    valid = [s for s in sessions if s.get('quality', 0) > 0
             and s.get('complexity') and s.get('energy', 0) > 0]

    if len(valid) < 20:
        # Rule-based fallback
        if not valid:
            return {"recommendation": "Med", "confidence": "rule-based",
                    "reason": "Not enough data yet — start with Med complexity",
                    "sessions_needed": 20 - len(valid)}

        last_3 = valid[:3]
        avg_quality = sum(s['quality'] for s in last_3) / len(last_3)
        avg_energy  = sum(s['energy']  for s in last_3) / len(last_3)
        last_complexity = last_3[0].get('complexity', 'Med')

        if avg_quality >= 80 and avg_energy >= 7 and last_complexity != 'Hard':
            rec = "Hard"
            reason = f"Avg quality {avg_quality:.0f}/100 + energy {avg_energy:.0f}/10 — ready for harder content"
        elif avg_quality <= 55 or avg_energy <= 4:
            rec = "Easy"
            reason = f"Avg quality {avg_quality:.0f}/100 or energy {avg_energy:.0f}/10 — consolidate before advancing"
        else:
            rec = "Med"
            reason = f"Avg quality {avg_quality:.0f}/100 — maintain current level"

        return {
            "recommendation": rec,
            "confidence": "rule-based",
            "reason": reason,
            "sessions_needed": 20 - len(valid)
        }

    else:
        # Phase 2: scikit-learn Logistic Regression
        try:
            from sklearn.linear_model import LogisticRegression
            from sklearn.preprocessing import LabelEncoder
            import numpy as np

            comp_map = {"Easy": 0, "Med": 1, "Hard": 2}
            X, y = [], []
            for i in range(len(valid) - 1):
                s = valid[i]
                next_s = valid[i+1]
                X.append([
                    s.get('quality', 50),
                    s.get('energy', 5),
                    comp_map.get(s.get('complexity','Med'), 1),
                    s.get('focus', 5),
                    s.get('pomodoros', 1)
                ])
                y.append(comp_map.get(next_s.get('complexity','Med'), 1))

            if len(set(y)) < 2:
                return {"recommendation": "Med", "confidence": "insufficient_variance",
                        "reason": "All sessions same complexity — vary your sessions",
                        "sessions_needed": 0}

            X_arr = np.array(X)
            model = LogisticRegression(max_iter=500, random_state=42)
            model.fit(X_arr, y)

            last = valid[0]
            X_pred = np.array([[
                last.get('quality', 50),
                last.get('energy', 5),
                comp_map.get(last.get('complexity','Med'), 1),
                last.get('focus', 5),
                last.get('pomodoros', 1)
            ]])

            pred = model.predict(X_pred)[0]
            proba = model.predict_proba(X_pred)[0]
            reverse_map = {0:"Easy", 1:"Med", 2:"Hard"}

            return {
                "recommendation": reverse_map[pred],
                "confidence": f"{max(proba):.0%} (ML)",
                "reason": f"Logistic Regression trained on {len(valid)} sessions",
                "sessions_needed": 0
            }

        except ImportError:
            return {"recommendation": "Med", "confidence": "sklearn not available",
                    "reason": "Install scikit-learn for ML predictions",
                    "sessions_needed": 0}

# ── FORGETTING CURVE ─────────────────────────────────────────────────────
def forgetting_curve_alert(words: list):
    """
    Ebbinghaus: R = e^(-t/S)
    Words not reviewed → estimated retention drops
    Returns words with <70% estimated retention
    """
    today = date.today()
    at_risk = []

    for w in words:
        if not w.get('added_date'):
            continue
        try:
            added = datetime.strptime(w['added_date'], "%Y-%m-%d").date()
            days_since = (today - added).days
            # Stability S depends on review count
            reviews = w.get('times_reviewed', 0)
            stability = max(1, reviews * 3 + 1)
            import math
            retention = math.exp(-days_since / stability)
            if retention < 0.70 and w.get('ready_for_story', 0) == 0:
                at_risk.append({
                    "word": w['word'],
                    "retention": f"{retention:.0%}",
                    "days_since": days_since,
                    "reviews": reviews
                })
        except:
            continue

    return sorted(at_risk, key=lambda x: x['days_since'], reverse=True)[:10]
