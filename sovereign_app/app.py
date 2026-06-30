import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from utils.db import init_db, get_stats, get_sessions, get_words, get_srs_due, get_srs_overdue, seed_words
from utils.ml_engine import get_oracle_message, calculate_streak, predict_difficulty, forgetting_curve_alert, is_rest_day, get_rest_days
import json

# ── PAGE CONFIG ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Sovereign Learning OS",
    page_icon="👑",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── INIT DB ────────────────────────────────────────────────────────────────
init_db()

# Seed words from english_words if DB is empty
conn_check = __import__('sqlite3').connect(
    os.path.join(os.path.dirname(__file__), 'data', 'sovereign.db')
)
word_count = conn_check.execute("SELECT COUNT(*) FROM words").fetchone()[0]
conn_check.close()

if word_count == 0:
    words_path = os.path.join(os.path.dirname(__file__), 'data', 'words_all.json')
    if os.path.exists(words_path):
        with open(words_path, encoding='utf-8') as f:
            words_data = json.load(f)
        seed_words(words_data)

# ── CSS ────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-title {
        font-size: 2.2rem; font-weight: 800;
        color: #1A3A5C; margin-bottom: 0;
    }
    .subtitle {
        font-size: 1rem; color: #5D6D7E;
        margin-top: 0; margin-bottom: 1.5rem;
    }
    .kpi-card {
        background: white; border-radius: 12px;
        padding: 1.2rem; text-align: center;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        border-left: 4px solid #1A3A5C;
    }
    .kpi-value {
        font-size: 2.4rem; font-weight: 800;
        color: #1A3A5C; line-height: 1;
    }
    .kpi-label {
        font-size: 0.85rem; color: #5D6D7E;
        margin-top: 0.3rem;
    }
    .oracle-box {
        border-radius: 12px; padding: 1.2rem;
        margin: 1rem 0; font-size: 1.05rem;
    }
    .oracle-red    { background:#FADBD8; border-left:5px solid #E74C3C; color:#922B21; }
    .oracle-orange { background:#FEF9E7; border-left:5px solid #F39C12; color:#9A7D0A; }
    .oracle-green  { background:#D5F5E3; border-left:5px solid #27AE60; color:#1E8449; }
    .oracle-blue   { background:#EBF5FB; border-left:5px solid #2E86C1; color:#1A5276; }
    .action-box {
        background:#F4F6F6; border-radius:8px;
        padding:0.8rem 1rem; margin-top:0.5rem;
        font-weight:600; color:#1A3A5C;
    }
    .streak-box {
        background: linear-gradient(135deg, #1A3A5C, #2E75B6);
        color: white; border-radius: 12px;
        padding: 1rem; text-align: center;
    }
    .rest-badge {
        background:#D5F5E3; color:#1E8449;
        border-radius:20px; padding:0.3rem 0.8rem;
        font-size:0.85rem; font-weight:600;
    }
    [data-testid="stSidebar"] {
        background: #1A3A5C;
    }
    [data-testid="stSidebar"] * {
        color: white !important;
    }
</style>
""", unsafe_allow_html=True)

# ── SIDEBAR ────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 👑 Sovereign OS")
    st.markdown("---")
    page = st.radio("Navigate", [
        "🏠 Command Center",
        "⚡ Log Session",
        "🧠 Neural SRS",
        "📝 Vocabulary",
        "🔍 Error Vault",
        "📚 Story Generator",
        "📊 Weekly Fingerprint",
        "🎬 Course Tracker",
        "⚙️ Settings"
    ], label_visibility="collapsed")

    st.markdown("---")
    rest_days = get_rest_days()
    today_rest = is_rest_day()
    if today_rest:
        st.markdown(f'<span class="rest-badge">🌿 Rest Day</span>',
                    unsafe_allow_html=True)
    else:
        streak = calculate_streak()
        st.markdown(f"🔥 **Streak:** {streak} days")

    stats = get_stats()
    st.markdown(f"⚡ **Sessions:** {stats['total_sessions']}")
    st.markdown(f"📝 **Words:** {stats['total_words']}")
    if stats['srs_overdue'] > 0:
        st.markdown(f"🚨 **Overdue:** {stats['srs_overdue']}")

# ── PAGES ──────────────────────────────────────────────────────────────────

# ── 1. COMMAND CENTER ──────────────────────────────────────────────────────
if page == "🏠 Command Center":
    st.markdown('<p class="main-title">👑 Command Center</p>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">Open this first and last every session</p>',
                unsafe_allow_html=True)

    stats    = get_stats()
    sessions = get_sessions(50)
    overdue  = get_srs_overdue()
    due      = get_srs_due()

    # ── Oracle ──
    oracle = get_oracle_message(sessions, len(overdue), len(due))
    color_map = {"red":"oracle-red","orange":"oracle-orange",
                 "green":"oracle-green","blue":"oracle-blue"}
    css_class = color_map.get(oracle['color'], 'oracle-green')

    st.markdown(f"""
    <div class="oracle-box {css_class}">
        <strong>{oracle['emoji']} Oracle says:</strong><br>
        {oracle['message']}
        <div class="action-box">▶ {oracle['action']}</div>
    </div>
    """, unsafe_allow_html=True)

    # ── KPI Cards ──
    c1,c2,c3,c4,c5,c6 = st.columns(6)
    streak = calculate_streak()

    kpis = [
        (c1, streak, "🔥 Streak", "days"),
        (c2, stats['total_sessions'], "✅ Sessions", "done"),
        (c3, f"{stats['avg_quality']:.0f}", "⭐ Avg Quality", "/100"),
        (c4, f"{stats['output_pct']:.0f}%", "🗣️ Output", "ratio"),
        (c5, stats['total_pomodoros'], "🍅 Pomodoros", "total"),
        (c6, stats['srs_overdue'], "🚨 Overdue", "reviews"),
    ]
    for col, val, label, unit in kpis:
        with col:
            st.markdown(f"""
            <div class="kpi-card">
                <div class="kpi-value">{val}</div>
                <div class="kpi-label">{label}<br><small>{unit}</small></div>
            </div>""", unsafe_allow_html=True)

    st.markdown("---")

    # ── Adaptive Difficulty ──
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("### 🎯 Next Session Recommendation")
        diff = predict_difficulty(sessions)
        color = {"Easy":"🟢","Med":"🟡","Hard":"🔴"}.get(diff['recommendation'],"🟡")
        st.markdown(f"**{color} {diff['recommendation']} complexity**")
        st.caption(diff['reason'])
        if diff['sessions_needed'] > 0:
            st.progress(
                max(0, (20 - diff['sessions_needed']) / 20),
                text=f"ML unlocks after {diff['sessions_needed']} more sessions"
            )

    with col_b:
        st.markdown("### 📉 Forgetting Risk")
        words = get_words()
        at_risk = forgetting_curve_alert(words)
        if at_risk:
            for w in at_risk[:5]:
                st.markdown(
                    f"⚠️ **{w['word']}** — {w['retention']} retention "
                    f"({w['days_since']} days ago, {w['reviews']} reviews)"
                )
        else:
            st.success("No words at forgetting risk today.")

    # ── Recent sessions ──
    st.markdown("---")
    st.markdown("### 📋 Recent Sessions")
    if sessions:
        import pandas as pd
        df = pd.DataFrame(sessions[:10])[
            ['date','category','activity','energy','quality','io_type','status']
        ]
        df.columns = ['Date','Category','Activity','Energy','Quality','I/O','Status']
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No sessions yet — log your first session to activate the Oracle.")

# ── 2. LOG SESSION ─────────────────────────────────────────────────────────
elif page == "⚡ Log Session":
    st.markdown('<p class="main-title">⚡ Log Session</p>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">30 seconds — be honest</p>', unsafe_allow_html=True)

    if is_rest_day():
        st.warning(f"🌿 Today is your rest day ({', '.join(get_rest_days())}). "
                   "You can still log if you choose to study.")

    with st.form("session_form", clear_on_submit=True):
        col1, col2 = st.columns(2)

        with col1:
            session_date = st.date_input("📅 Date", value=__import__('datetime').date.today())
            category = st.selectbox("📂 Category", [
                "ZAmerican – Phonics","ZAmerican – Grammar","ZAmerican – Reading",
                "ZAmerican – Speaking","ZAmerican – Listening","ZAmerican – Writing",
                "ZAmerican – Tips","Gateway – Employment","Gateway – Interview",
                "Gateway – Abbreviations","Gateway – Describe Yourself",
                "Abeer – Sessions","Self – Vocab","Self – AI Story","Self – Error Review"
            ])
            source = st.selectbox("🎯 Source", [
                "ZAmerican English","Gateway B1 Course","Abeer Course",
                "Memrise","YouGlish","HelloTalk","Lingbe","Hilokal",
                "News in Levels","Ello","Episoden","English Grammar in Use",
                "TOEFL Writing","TOEFL Speaking","Elllo.org",
                "ChatGPT","Perplexity","Podcast","Book","Other"
            ])
            activity = st.selectbox("🏃 Activity", [
                "Watch Episode","Shadowing","Listening","Speaking – Voice Note",
                "Speaking – Conversation","Reading","Writing – Paragraph",
                "Writing – Story","Grammar Drill","Vocabulary Review",
                "Spaced Rep Review","AI Story Generation","Interview Practice",
                "Error Review Session"
            ])

        with col2:
            energy = st.slider("🔋 Energy (1-10)", 1, 10, 7,
                               help="1=exhausted, 10=peak performance")
            focus = st.slider("🎯 Focus (1-10)", 1, 10, 7)
            quality = st.slider("⭐ Quality (0-100)", 0, 100, 70,
                                help="How well did you understand/perform?")
            complexity = st.select_slider("🏋️ Complexity",
                                          options=["Easy","Med","Hard"], value="Med")

        st.markdown("---")
        col3, col4, col5 = st.columns(3)
        with col3:
            duration = st.number_input("⏱️ Duration (min)", 0, 300, 45)
            pomodoros = st.number_input("🍅 Pomodoros", 0, 12, 0,
                                        help="Number of 25-min Focus To-Do cycles")
        with col4:
            speaking_min = st.number_input("🗣️ Speaking (min)", 0, 120, 0)
            immersion_min = st.number_input("👂 Immersion (min)",0,180,0,
                                            help="Passive exposure: podcast, series, etc.")
        with col5:
            io_type = st.radio("📊 Input or Output?", ["Input","Output"],
                               help="Input=listening/reading, Output=speaking/writing")
            context_switch = st.radio("⚠️ Context Switch?", ["No","Yes"],
                                      help="Did you mix 2+ different sources this session?")

        phrase = st.text_input("💬 Real-World Phrase (optional)",
                               placeholder="e.g. I need to make a firm decision")
        notes = st.text_area("📝 Notes", height=60, placeholder="What did you cover?")
        status = st.selectbox("✅ Status", ["✅","❌","🔄"])

        submitted = st.form_submit_button("💾 Log Session", use_container_width=True,
                                          type="primary")

    if submitted:
        # Auto-detect skill from activity
        skill_map = {
            "Watch Episode":"Pronunciation","Shadowing":"Pronunciation",
            "Listening":"Listening","Speaking – Voice Note":"Speaking",
            "Speaking – Conversation":"Speaking","Reading":"Reading",
            "Writing – Paragraph":"Writing","Writing – Story":"Writing",
            "Grammar Drill":"Grammar","Vocabulary Review":"Vocabulary",
            "Spaced Rep Review":"Memory","AI Story Generation":"Vocabulary",
            "Interview Practice":"Speaking","Error Review Session":"Accuracy"
        }
        skill = skill_map.get(activity, "Vocabulary")

        from utils.db import log_session
        log_session({
            "date": str(session_date),
            "category": category, "source": source,
            "activity": activity, "skill": skill,
            "focus": focus, "energy": energy,
            "complexity": complexity, "duration": duration,
            "quality": quality, "pomodoros": pomodoros,
            "immersion": immersion_min, "speaking": speaking_min,
            "io_type": io_type, "phrase": phrase,
            "notes": notes, "status": status,
            "context_switch": context_switch
        })
        # XP = Quality × Complexity multiplier × min(duration,60)/60 × 5
        mult = {"Easy":1.0,"Med":1.5,"Hard":2.0}.get(complexity,1.5)
        xp = round(quality * mult * min(duration,60)/60 * 5)
        st.success(f"✅ Session logged! XP earned: **{xp}** | Skill: **{skill}**")
        st.balloons()

# ── 3. NEURAL SRS ──────────────────────────────────────────────────────────
elif page == "🧠 Neural SRS":
    st.markdown('<p class="main-title">🧠 Neural SRS</p>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">Spaced Repetition — Ebbinghaus Forgetting Curve</p>',
                unsafe_allow_html=True)

    overdue = get_srs_overdue()
    due     = get_srs_due()

    if overdue:
        st.error(f"🚨 {len(overdue)} OVERDUE — review these NOW")
        for item in overdue:
            with st.expander(f"🔴 {item['topic']}", expanded=True):
                st.write(f"**Source:** {item.get('source','')}")
                st.write(f"**Learned:** {item.get('date_learned','')}")
                st.write(f"**Mastery:** {item.get('mastery','Weak')}")
                new_mastery = st.selectbox(
                    "Update mastery",
                    ["Weak","Fair","Good","Excellent"],
                    key=f"srs_{item['id']}",
                    index=["Weak","Fair","Good","Excellent"].index(item.get('mastery','Weak'))
                )
                if st.button("✅ Reviewed", key=f"rev_{item['id']}"):
                    import sqlite3
                    conn = sqlite3.connect(
                        os.path.join(os.path.dirname(__file__),'data','sovereign.db'))
                    conn.execute("UPDATE srs SET mastery=? WHERE id=?",
                                 (new_mastery, item['id']))
                    conn.commit(); conn.close()
                    st.success("Updated!"); st.rerun()

    elif due:
        st.warning(f"⏰ {len(due)} reviews due today")
        for item in due:
            with st.expander(f"🟡 {item['topic']}"):
                st.write(f"**Source:** {item.get('source','')}")
                if st.button("✅ Reviewed", key=f"due_{item['id']}"):
                    st.success("Marked reviewed!")
    else:
        st.success("✅ No reviews due — you are on track!")

    # Add manual SRS entry
    st.markdown("---")
    st.markdown("### ➕ Add to SRS manually")
    with st.form("srs_form", clear_on_submit=True):
        topic = st.text_input("Topic / Word")
        source = st.selectbox("Source", ["ZAmerican English","Gateway B1","Abeer Course",
                                          "Self","Other"])
        if st.form_submit_button("Add to SRS"):
            if topic:
                from datetime import timedelta
                from utils.db import get_conn
                ld = __import__('datetime').date.today()
                conn2 = get_conn()
                conn2.execute('''INSERT INTO srs
                    (topic,source,date_learned,review_1,review_3,review_7,review_14,review_30,mastery)
                    VALUES (?,?,?,?,?,?,?,?,?)''', (
                    topic, source, str(ld),
                    str(ld+timedelta(1)), str(ld+timedelta(3)),
                    str(ld+timedelta(7)), str(ld+timedelta(14)),
                    str(ld+timedelta(30)), "Weak"))
                conn2.commit(); conn2.close()
                st.success(f"'{topic}' added to SRS!")

# ── 4. VOCABULARY ──────────────────────────────────────────────────────────
elif page == "📝 Vocabulary":
    st.markdown('<p class="main-title">📝 Vocabulary Matrix</p>', unsafe_allow_html=True)
    st.markdown(f'<p class="subtitle">Your {len(get_words())} words — Context is everything</p>',
                unsafe_allow_html=True)

    words = get_words()
    import pandas as pd

    # Filters
    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        filter_mastery = st.selectbox("Filter by Mastery",
                                       ["All","Weak","Fair","Good","Excellent"])
    with col_f2:
        filter_ready = st.checkbox("Ready for AI Story only")
    with col_f3:
        search = st.text_input("Search word", placeholder="Type to search...")

    filtered = words
    if filter_mastery != "All":
        filtered = [w for w in filtered if w.get('mastery') == filter_mastery]
    if filter_ready:
        filtered = [w for w in filtered if w.get('ready_for_story') == 1]
    if search:
        filtered = [w for w in filtered if search.lower() in w['word'].lower()]

    st.caption(f"Showing {len(filtered)} of {len(words)} words")

    if filtered:
        df = pd.DataFrame(filtered)[[
            'word','pos','arabic_meaning','collocation','context_use',
            'example_sentence','mastery','ready_for_story'
        ]]
        df.columns = ['Word','PoS','Arabic','Collocation','Context',
                      'Example','Mastery','Ready?']
        df['Ready?'] = df['Ready?'].apply(lambda x: "✅" if x else "⬜")
        st.dataframe(df, use_container_width=True, hide_index=True)

    # Add new word
    st.markdown("---")
    st.markdown("### ➕ Add New Word")
    with st.form("word_form", clear_on_submit=True):
        c1,c2 = st.columns(2)
        with c1:
            new_word = st.text_input("Word / Phrase")
            pos = st.selectbox("Part of Speech",
                               ["noun","verb","adjective","adverb","phrase","idiom","abbreviation"])
            arabic = st.text_input("Arabic Meaning")
        with c2:
            definition = st.text_area("English Definition [source]", height=68)
            collocation = st.text_input("Collocation")
            context_use = st.selectbox("Context & Use",
                                        ["Daily Conversation","Work","Travel","Culture","Grammar","All"])
        example = st.text_input("Example Sentence")
        source_w = st.selectbox("Source",
                                 ["Self","ZAmerican English","Gateway B1","Abeer Course"])
        if st.form_submit_button("Add Word", type="primary"):
            if new_word:
                from utils.db import get_conn
                conn3 = get_conn()
                import datetime as dt
                conn3.execute('''INSERT OR IGNORE INTO words
                    (word,pos,arabic_meaning,english_definition,collocation,
                     context_use,example_sentence,source,added_date)
                    VALUES (?,?,?,?,?,?,?,?,?)''',
                    (new_word, pos, arabic, definition, collocation,
                     context_use, example, source_w, str(dt.date.today())))
                conn3.commit(); conn3.close()
                st.success(f"'{new_word}' added!")

# ── 5. ERROR VAULT ─────────────────────────────────────────────────────────
elif page == "🔍 Error Vault":
    st.markdown('<p class="main-title">🔍 Error Vault</p>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">Log every mistake → Auto-adds to SRS → Never repeat</p>',
                unsafe_allow_html=True)

    errors = get_errors()
    if errors:
        import pandas as pd
        df_e = pd.DataFrame(errors)[
            ['date','error_type','mistake','correct_form','context_sentence','fixed']
        ]
        df_e.columns = ['Date','Type','Mistake ❌','Correct ✅','Context','Fixed']
        df_e['Fixed'] = df_e['Fixed'].apply(lambda x: "✅" if x else "⬜")
        st.dataframe(df_e, use_container_width=True, hide_index=True)

        # Pattern analysis
        st.markdown("### 🔮 Error Patterns")
        types = {}
        for e in errors:
            t = e.get('error_type','')
            types[t] = types.get(t,0) + 1
        for t,count in sorted(types.items(), key=lambda x:-x[1]):
            pct = count/len(errors)*100
            st.progress(pct/100, text=f"{t}: {count} errors ({pct:.0f}%)")
    else:
        st.info("No errors logged yet — every mistake is a learning opportunity.")

    st.markdown("---")
    st.markdown("### ➕ Log New Error")
    with st.form("error_form", clear_on_submit=True):
        c1,c2 = st.columns(2)
        with c1:
            err_type = st.selectbox("Error Type",
                ["Grammar","Pronunciation","Collocation","Word Choice",
                 "Fluency","Interview","Spelling"])
            mistake = st.text_input("Your Mistake ❌")
            correct = st.text_input("Correct Form ✅")
        with c2:
            context = st.text_area("Context Sentence", height=68)
            err_source = st.selectbox("Corrected by",
                ["ZAmerican Session","Gateway Session","Abeer Session",
                 "Perplexity/ChatGPT","Self-noticed","Teacher"])
            add_srs = st.checkbox("Add to SRS automatically ✅", value=True,
                                   help="Ebbinghaus: auto-schedules review +1,+3,+7,+14,+30 days")

        if st.form_submit_button("Log Error", type="primary"):
            if mistake and correct:
                from utils.db import log_error
                log_error({
                    "error_type": err_type, "mistake": mistake,
                    "correct_form": correct, "context": context,
                    "source": err_source, "add_to_srs": add_srs
                })
                msg = "Error logged!"
                if add_srs:
                    msg += " Auto-added to SRS for review tomorrow."
                st.success(msg)

# ── 6. STORY GENERATOR ─────────────────────────────────────────────────────
elif page == "📚 Story Generator":
    st.markdown('<p class="main-title">📚 Story Generator</p>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">Select words → Copy prompt → Paste to Perplexity → Save story</p>',
                unsafe_allow_html=True)

    words = get_words()
    ready_words = [w for w in words if w.get('ready_for_story') == 1]

    col_s1, col_s2 = st.columns([2,1])
    with col_s1:
        st.markdown(f"### Step 1: Select Words ({len(ready_words)} ready ✅)")
        if words:
            import pandas as pd
            word_options = {w['word']: w for w in words}
            selected = st.multiselect(
                "Choose words for your story",
                options=[w['word'] for w in words],
                default=[w['word'] for w in ready_words[:10]],
                placeholder="Search and select words..."
            )

    with col_s2:
        st.markdown("### Context")
        context_type = st.selectbox("Story Context",
                                     ["Conversation","Travel","Business","Culture"])
        level = st.selectbox("Target Level", ["B1→B2","B2→C1","C1→C2"])

    if selected:
        words_str = ", ".join(selected)
        prompt = f"""You are an expert ESL teacher ({level} level). Using ONLY these words:

{words_str}

1. STORY (3-4 micro-paragraphs, max 4 sentences each):
   • Context: {context_type}
   • Use connectors: Consequently, Moving to, In parallel, Nevertheless
   • Bold every target word

2. VOCABULARY MATRIX (strict 8-column table):
   # | Word | PoS | Arabic Meaning | English Definition [Oxford/Cambridge] | Collocation | Context & Use | Example Sentence

3. LEVEL ASSESSMENT:
   • 2-3 advanced structures used
   • Cultural Note: real-world usage

4. EXERCISES:
   • Exercise 1: Fill in the blanks (3 sentences)
   • Exercise 2: Dialogue Completion
   • Exercise 3: Production Task (mini email using the words)

5. SERVICES ON REQUEST:
   Arabic translation | Extra exercises | B1 simplified version

Words to use: {words_str}"""

        st.markdown("### Step 2: Copy This Prompt to Perplexity")
        st.code(prompt, language="text")
        st.caption("👆 Click to copy → Open perplexity.ai → Paste → Generate")

        st.markdown("---")
        st.markdown("### Step 3: Save Your Story")
        with st.form("story_form", clear_on_submit=True):
            story_text = st.text_area("Paste story here", height=200,
                                       placeholder="Paste the story Perplexity generated...")
            exercises_done = st.multiselect("Exercises completed",
                                            ["Exercise 1: Fill blanks",
                                             "Exercise 2: Dialogue",
                                             "Exercise 3: Production Task"])
            story_quality = st.slider("Story quality (1-5)", 1, 5, 4)
            add_story_srs = st.checkbox("Add story to SRS for review", value=True)

            if st.form_submit_button("💾 Save Story", type="primary"):
                if story_text:
                    from utils.db import get_conn
                    import datetime as dt, json as js
                    conn4 = get_conn()
                    conn4.execute('''INSERT INTO stories
                        (date,context,words_used,word_count,story_text,exercises,quality,added_to_srs)
                        VALUES (?,?,?,?,?,?,?,?)''', (
                        str(dt.date.today()), context_type,
                        js.dumps(selected), len(selected),
                        story_text, js.dumps(exercises_done),
                        story_quality, 1 if add_story_srs else 0
                    ))
                    story_id = conn4.lastrowid
                    if add_story_srs:
                        ld = dt.date.today()
                        from datetime import timedelta
                        conn4.execute('''INSERT INTO srs
                            (topic,source,date_learned,review_1,review_3,review_7,review_14,review_30,mastery,story_id)
                            VALUES (?,?,?,?,?,?,?,?,?,?)''', (
                            f"Story #{story_id}: {', '.join(selected[:3])}...",
                            "Perplexity Story Generator",
                            str(ld), str(ld+timedelta(1)), str(ld+timedelta(3)),
                            str(ld+timedelta(7)), str(ld+timedelta(14)),
                            str(ld+timedelta(30)), "Weak", story_id
                        ))
                    conn4.commit(); conn4.close()
                    st.success(f"Story saved! {'Added to SRS.' if add_story_srs else ''}")

# ── 7. WEEKLY FINGERPRINT ──────────────────────────────────────────────────
elif page == "📊 Weekly Fingerprint":
    st.markdown('<p class="main-title">📊 Weekly Fingerprint</p>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">Open weekly — not daily | Your learning DNA</p>',
                unsafe_allow_html=True)

    sessions = get_sessions(200)
    import datetime as dt
    import pandas as pd

    today = dt.date.today()
    this_week_start = str(today - dt.timedelta(days=7))
    last_week_start = str(today - dt.timedelta(days=14))

    this_week = [s for s in sessions if s.get('date','') >= this_week_start
                 and s.get('status') == '✅']
    last_week = [s for s in sessions if last_week_start <= s.get('date','') < this_week_start
                 and s.get('status') == '✅']

    rest_days = get_rest_days()
    active_days = [d for d in ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
                   if d not in rest_days]

    st.info(f"Rest day(s): {', '.join(rest_days)} | Active days target: {len(active_days)}/week")

    metrics = [
        ("Sessions", len(this_week), len(last_week), f"≥{len(active_days)}/week"),
        ("Output Sessions",
         sum(1 for s in this_week if s.get('io_type')=='Output'),
         sum(1 for s in last_week if s.get('io_type')=='Output'),
         "≥40%"),
        ("Pomodoros",
         sum(s.get('pomodoros',0) for s in this_week),
         sum(s.get('pomodoros',0) for s in last_week),
         f"≥{len(active_days)*2}/week"),
        ("Speaking Min",
         sum(s.get('speaking_min',0) for s in this_week),
         sum(s.get('speaking_min',0) for s in last_week),
         "≥30 min"),
        ("Avg Quality",
         round(sum(s.get('quality',0) for s in this_week)/max(len(this_week),1)),
         round(sum(s.get('quality',0) for s in last_week)/max(len(last_week),1)),
         "≥70"),
        ("Context Switches",
         sum(1 for s in this_week if s.get('context_switch','No').startswith('Yes')),
         sum(1 for s in last_week if s.get('context_switch','No').startswith('Yes')),
         "≤2/week"),
    ]

    cols = st.columns(3)
    for i, (label, this_v, last_v, target) in enumerate(metrics):
        with cols[i % 3]:
            trend = "↑" if this_v > last_v else ("↓" if this_v < last_v else "→")
            color = "normal" if trend == "→" else ("inverse" if trend == "↓" else "normal")
            st.metric(label=f"{label} (target: {target})",
                      value=this_v, delta=f"{trend} vs last week ({last_v})")

# ── 8. COURSE TRACKER ──────────────────────────────────────────────────────
elif page == "🎬 Course Tracker":
    st.markdown('<p class="main-title">🎬 Course Tracker</p>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">ZAmerican English Level 1 — 130 Real Episodes</p>',
                unsafe_allow_html=True)

    courses_data_path = os.path.join(os.path.dirname(__file__), 'data', 'courses.json')
    if os.path.exists(courses_data_path):
        with open(courses_data_path, encoding='utf-8') as f:
            courses = json.load(f)

        for course_name, episodes in courses.items():
            done = sum(1 for e in episodes if e.get('status') == '✅')
            pct = done / max(len(episodes), 1)
            with st.expander(f"{course_name} — {done}/{len(episodes)} ✅", expanded=False):
                st.progress(pct, text=f"{pct:.0%} complete")
                for i, ep in enumerate(episodes):
                    c1, c2, c3 = st.columns([4, 2, 1])
                    with c1:
                        st.markdown(f"**{i+1}.** {ep['title']}")
                    with c2:
                        if ep.get('link'):
                            st.link_button("▶ Watch", ep['link'])
                    with c3:
                        status = ep.get('status', '⬜')
                        new_status = st.selectbox("", ["⬜","✅","❌","🔄"],
                                                   index=["⬜","✅","❌","🔄"].index(status),
                                                   key=f"ep_{course_name}_{i}",
                                                   label_visibility="collapsed")
                        if new_status != status:
                            courses[course_name][i]['status'] = new_status
                            with open(courses_data_path,'w',encoding='utf-8') as f:
                                json.dump(courses, f, ensure_ascii=False, indent=2)
                            st.rerun()
    else:
        st.info("Course data not found. Please ensure courses.json is in the data folder.")

# ── 9. SETTINGS ────────────────────────────────────────────────────────────
elif page == "⚙️ Settings":
    st.markdown('<p class="main-title">⚙️ Settings</p>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">Configure your system — rest days, goals, preferences</p>',
                unsafe_allow_html=True)

    from utils.ml_engine import set_rest_day, get_rest_days
    from utils.db import get_conn

    # Rest Days
    st.markdown("### 🌿 Rest Days")
    st.caption("Streak will not break on rest days. Oracle will not alert on rest days.")

    all_days = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    current_rest = get_rest_days()

    new_rest = st.multiselect(
        "Select your rest day(s)",
        options=all_days,
        default=current_rest,
        max_selections=2
    )

    # Override for this week
    st.markdown("#### This week's exception")
    override_day = st.selectbox("Change rest day this week only (optional)",
                                 ["No change"] + all_days)

    if st.button("💾 Save Rest Day Settings", type="primary"):
        days_to_save = list(new_rest)
        if override_day != "No change":
            # Remove default, add override
            if current_rest and current_rest[0] in days_to_save:
                days_to_save.remove(current_rest[0])
            if override_day not in days_to_save:
                days_to_save.append(override_day)
        set_rest_day(days_to_save if days_to_save else new_rest)
        st.success(f"Rest day set to: {', '.join(days_to_save or new_rest)}")

    st.markdown("---")

    # Weekly goals
    st.markdown("### 🎯 Weekly Goals")
    conn_s = get_conn()
    conn_s.execute('''CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)''')

    def get_setting(key, default):
        row = conn_s.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row[0] if row else str(default)

    col_g1, col_g2 = st.columns(2)
    with col_g1:
        goal_sessions = st.number_input("Sessions per week", 1, 14,
                                         int(get_setting('goal_sessions', 5)))
        goal_pomodoros = st.number_input("Pomodoros per week", 1, 50,
                                          int(get_setting('goal_pomodoros', 10)))
    with col_g2:
        goal_speaking = st.number_input("Speaking minutes per week", 0, 300,
                                         int(get_setting('goal_speaking', 30)))
        goal_output_pct = st.slider("Target Output %", 20, 60,
                                     int(get_setting('goal_output_pct', 40)))

    if st.button("💾 Save Goals", type="primary"):
        for key, val in [('goal_sessions', goal_sessions),
                          ('goal_pomodoros', goal_pomodoros),
                          ('goal_speaking', goal_speaking),
                          ('goal_output_pct', goal_output_pct)]:
            conn_s.execute("INSERT OR REPLACE INTO settings (key,value) VALUES (?,?)",
                           (key, str(val)))
        conn_s.commit()
        st.success("Goals saved!")

    conn_s.close()

    st.markdown("---")
    st.markdown("### 📊 Data Export")
    sessions_all = get_sessions(1000)
    if sessions_all:
        import pandas as pd, io
        df_export = pd.DataFrame(sessions_all)
        buffer = io.BytesIO()
        df_export.to_excel(buffer, index=False, engine='openpyxl')
        st.download_button(
            "📥 Export Sessions to Excel",
            data=buffer.getvalue(),
            file_name=f"sovereign_sessions_{__import__('datetime').date.today()}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
