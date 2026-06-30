import sqlite3
import os
import json
from datetime import date, datetime

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'sovereign.db')

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    c = conn.cursor()

    # Sessions table
    c.execute('''CREATE TABLE IF NOT EXISTS sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT NOT NULL,
        category TEXT,
        source TEXT,
        activity TEXT,
        skill TEXT,
        focus INTEGER,
        energy INTEGER,
        complexity TEXT,
        duration_min INTEGER,
        quality INTEGER,
        pomodoros INTEGER,
        immersion_min INTEGER,
        speaking_min INTEGER,
        io_type TEXT,
        real_world_phrase TEXT,
        notes TEXT,
        status TEXT DEFAULT '⬜',
        context_switch TEXT DEFAULT 'No',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    # Words table
    c.execute('''CREATE TABLE IF NOT EXISTS words (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        word TEXT NOT NULL,
        pos TEXT,
        arabic_meaning TEXT,
        english_definition TEXT,
        collocation TEXT,
        context_use TEXT,
        example_sentence TEXT,
        your_example TEXT,
        recognition INTEGER DEFAULT 0,
        production INTEGER DEFAULT 0,
        mastery TEXT DEFAULT 'Weak',
        ready_for_story INTEGER DEFAULT 0,
        source TEXT DEFAULT 'Self',
        added_date TEXT,
        times_reviewed INTEGER DEFAULT 0
    )''')

    # Errors table
    c.execute('''CREATE TABLE IF NOT EXISTS errors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT NOT NULL,
        error_type TEXT,
        mistake TEXT,
        correct_form TEXT,
        context_sentence TEXT,
        source TEXT,
        times_repeated INTEGER DEFAULT 1,
        fixed INTEGER DEFAULT 0,
        add_to_srs INTEGER DEFAULT 0
    )''')

    # Stories table
    c.execute('''CREATE TABLE IF NOT EXISTS stories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT NOT NULL,
        context TEXT,
        words_used TEXT,
        word_count INTEGER,
        story_text TEXT,
        exercises TEXT,
        quality INTEGER,
        added_to_srs INTEGER DEFAULT 0
    )''')

    # SRS table
    c.execute('''CREATE TABLE IF NOT EXISTS srs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        topic TEXT NOT NULL,
        source TEXT,
        date_learned TEXT,
        review_1 TEXT,
        review_3 TEXT,
        review_7 TEXT,
        review_14 TEXT,
        review_30 TEXT,
        mastery TEXT DEFAULT 'Weak',
        error_id INTEGER,
        story_id INTEGER
    )''')

    conn.commit()
    conn.close()

def log_session(data: dict):
    conn = get_conn()
    c = conn.cursor()
    c.execute('''INSERT INTO sessions
        (date,category,source,activity,skill,focus,energy,complexity,
         duration_min,quality,pomodoros,immersion_min,speaking_min,
         io_type,real_world_phrase,notes,status,context_switch)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''', (
        data.get('date', str(date.today())),
        data.get('category',''), data.get('source',''),
        data.get('activity',''), data.get('skill',''),
        data.get('focus',5), data.get('energy',5),
        data.get('complexity','Med'), data.get('duration',0),
        data.get('quality',0), data.get('pomodoros',0),
        data.get('immersion',0), data.get('speaking',0),
        data.get('io_type','Input'), data.get('phrase',''),
        data.get('notes',''), data.get('status','✅'),
        data.get('context_switch','No')
    ))
    conn.commit()
    conn.close()

def log_error(data: dict):
    conn = get_conn()
    c = conn.cursor()
    c.execute('''INSERT INTO errors
        (date,error_type,mistake,correct_form,context_sentence,source,add_to_srs)
        VALUES (?,?,?,?,?,?,?)''', (
        data.get('date', str(date.today())),
        data.get('error_type','Grammar'),
        data.get('mistake',''), data.get('correct_form',''),
        data.get('context',''), data.get('source',''),
        1 if data.get('add_to_srs') else 0
    ))
    err_id = c.lastrowid
    # Auto-add to SRS if flagged
    if data.get('add_to_srs'):
        from datetime import timedelta
        ld = date.today()
        c.execute('''INSERT INTO srs
            (topic,source,date_learned,review_1,review_3,review_7,review_14,review_30,mastery,error_id)
            VALUES (?,?,?,?,?,?,?,?,?,?)''', (
            f"Error: {data.get('mistake','')} → {data.get('correct_form','')}",
            data.get('source',''),
            str(ld),
            str(ld + timedelta(days=1)),
            str(ld + timedelta(days=3)),
            str(ld + timedelta(days=7)),
            str(ld + timedelta(days=14)),
            str(ld + timedelta(days=30)),
            'Weak', err_id
        ))
    conn.commit()
    conn.close()

def add_word(word: str, example: str = '', source: str = 'Self'):
    conn = get_conn()
    c = conn.cursor()
    # Check if exists
    existing = c.execute('SELECT id FROM words WHERE word=?', (word,)).fetchone()
    if not existing:
        c.execute('''INSERT INTO words (word,example_sentence,source,added_date)
                     VALUES (?,?,?,?)''', (word, example, source, str(date.today())))
    conn.commit()
    conn.close()

def get_sessions(limit=100):
    conn = get_conn()
    rows = conn.execute(
        'SELECT * FROM sessions ORDER BY date DESC LIMIT ?', (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_words():
    conn = get_conn()
    rows = conn.execute('SELECT * FROM words ORDER BY id').fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_errors(limit=50):
    conn = get_conn()
    rows = conn.execute(
        'SELECT * FROM errors ORDER BY date DESC LIMIT ?', (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_srs_due():
    today = str(date.today())
    conn = get_conn()
    rows = conn.execute(
        '''SELECT * FROM srs WHERE
           review_1=? OR review_3=? OR review_7=? OR review_14=? OR review_30=?
           ORDER BY date_learned''',
        (today,today,today,today,today)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_srs_overdue():
    today = str(date.today())
    conn = get_conn()
    rows = conn.execute(
        '''SELECT * FROM srs WHERE
           (review_1<?  AND mastery="Weak") OR
           (review_3<?  AND mastery="Weak") OR
           (review_7<?  AND mastery!="Excellent") OR
           (review_14<? AND mastery!="Excellent") OR
           (review_30<? AND mastery!="Excellent")
           ORDER BY date_learned''',
        (today,today,today,today,today)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_stats():
    conn = get_conn()
    stats = {}
    stats['total_sessions'] = conn.execute(
        "SELECT COUNT(*) FROM sessions WHERE status='✅'"
    ).fetchone()[0]
    stats['total_words'] = conn.execute(
        "SELECT COUNT(*) FROM words"
    ).fetchone()[0]
    stats['total_errors'] = conn.execute(
        "SELECT COUNT(*) FROM errors"
    ).fetchone()[0]
    stats['avg_quality'] = conn.execute(
        "SELECT AVG(quality) FROM sessions WHERE status='✅' AND quality>0"
    ).fetchone()[0] or 0
    stats['output_pct'] = conn.execute(
        "SELECT ROUND(100.0*SUM(CASE WHEN io_type='Output' THEN 1 ELSE 0 END)/MAX(COUNT(*),1)) FROM sessions WHERE status='✅'"
    ).fetchone()[0] or 0
    stats['total_pomodoros'] = conn.execute(
        "SELECT SUM(pomodoros) FROM sessions WHERE status='✅'"
    ).fetchone()[0] or 0
    stats['total_speaking_min'] = conn.execute(
        "SELECT SUM(speaking_min) FROM sessions WHERE status='✅'"
    ).fetchone()[0] or 0
    stats['ready_for_story'] = conn.execute(
        "SELECT COUNT(*) FROM words WHERE ready_for_story=1"
    ).fetchone()[0]
    stats['srs_due'] = len(get_srs_due())
    stats['srs_overdue'] = len(get_srs_overdue())
    conn.close()
    return stats

def seed_words(words_list):
    """Import words from english_words.xlsx data"""
    conn = get_conn()
    c = conn.cursor()
    for word, example in words_list:
        existing = c.execute('SELECT id FROM words WHERE word=?',(word,)).fetchone()
        if not existing:
            c.execute('''INSERT INTO words (word,example_sentence,source,added_date)
                         VALUES (?,?,?,?)''',
                      (word, example or '', 'Self', str(date.today())))
    conn.commit()
    conn.close()
