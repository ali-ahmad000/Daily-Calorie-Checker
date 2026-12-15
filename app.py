"""Calorie Tracker for everyday Pakistani meals.

UI: Streamlit | AI tips: free Groq model | Storage: data.json next to this file.
Values are estimates and general guidance, not medical advice.
"""
import json
import os
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Calorie Tracker", page_icon="🥗", layout="centered")

# ----------------------------------------------------------------------------
# Settings
# ----------------------------------------------------------------------------
DATA_FILE = Path("data.json")
GROQ_MODELS = ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"]  # tried in order
MEALS = ["Breakfast", "Lunch", "Dinner", "Snacks"]
MEAL_ICON = {"Breakfast": "🌅", "Lunch": "☀️", "Dinner": "🌙", "Snacks": "🍎"}
MIN_KCAL = {"Male": 1500, "Female": 1200}  # never recommend below this
ACTIVITY = {
    "Sedentary (desk job, little exercise)": 1.2,
    "Lightly active (exercise 1-3 days a week)": 1.375,
    "Moderately active (exercise 3-5 days a week)": 1.55,
    "Very active (hard exercise 6-7 days a week)": 1.725,
}
GOALS = {
    "Maintain weight": 0,
    "Gradual loss (about 0.4 kg a week)": -400,
    "Gradual gain (about 0.25 kg a week)": 300,
}
SPLIT = {"protein": 0.20, "carbs": 0.50, "fat": 0.30}  # share of calories
DEFAULT_PROFILE = {
    "age": 30, "sex": "Male", "height_cm": 170.0, "weight": 70.0,
    "activity": list(ACTIVITY)[0], "goal": "Maintain weight", "pregnant": False,
}

# name, household portion, grams, kcal, protein g, carbs g, fat g (per portion, approximate)
BUILTIN_FOODS = [
    ("Roti", "1 medium", 40, 110, 3.5, 21, 1),
    ("Roti with ghee", "1 medium", 45, 140, 3.5, 21, 4.5),
    ("Plain paratha", "1 medium", 80, 260, 5, 34, 11),
    ("Aloo paratha", "1 medium", 120, 300, 6, 42, 12),
    ("Naan", "1 piece", 90, 260, 8, 45, 5),
    ("Puri", "1 piece", 40, 150, 2.5, 17, 8),
    ("Chawal (boiled rice)", "1 cup", 160, 210, 4, 46, 0.5),
    ("Pulao", "1 plate", 250, 380, 8, 58, 13),
    ("Chicken biryani", "1 plate", 300, 550, 25, 65, 20),
    ("Daal masoor", "1 katori", 200, 200, 11, 28, 5),
    ("Daal chana", "1 katori", 200, 260, 13, 32, 9),
    ("Daal mash", "1 katori", 200, 240, 13, 28, 8),
    ("Daal moong", "1 katori", 200, 190, 11, 26, 5),
    ("Chicken karahi", "1 serving", 200, 330, 28, 6, 22),
    ("Chicken salan", "1 katori", 200, 300, 24, 8, 19),
    ("Mutton karahi", "1 serving", 200, 400, 28, 6, 29),
    ("Beef nihari", "1 bowl", 250, 450, 30, 8, 33),
    ("Haleem", "1 bowl", 250, 330, 20, 32, 13),
    ("Keema", "1 katori", 200, 380, 28, 5, 27),
    ("Chana masala", "1 katori", 200, 280, 12, 36, 10),
    ("Aloo gobi", "1 katori", 200, 190, 4, 22, 10),
    ("Bhindi masala", "1 katori", 150, 140, 3, 12, 9),
    ("Palak paneer", "1 katori", 200, 320, 14, 9, 26),
    ("Mixed sabzi", "1 katori", 200, 160, 4, 20, 7),
    ("Chicken tikka", "2 pieces", 150, 250, 32, 3, 12),
    ("Seekh kabab", "2 pieces", 100, 250, 16, 4, 19),
    ("Shami kabab", "2 pieces", 100, 220, 12, 12, 14),
    ("Boiled egg", "1 large", 50, 78, 6.3, 0.6, 5.3),
    ("Omelette", "2 eggs", 110, 220, 13, 2, 17),
    ("Dahi (yoghurt)", "1 katori", 150, 95, 5, 7, 5.5),
    ("Raita", "1 katori", 150, 90, 4.5, 7, 5),
    ("Lassi (sweet)", "1 glass", 250, 200, 6, 32, 5),
    ("Lassi (salted)", "1 glass", 250, 110, 6, 9, 5),
    ("Chai (doodh patti)", "1 cup", 200, 110, 4.5, 11, 5),
    ("Green tea (no sugar)", "1 cup", 200, 2, 0, 0.5, 0),
    ("Milk (full cream)", "1 glass", 250, 160, 8, 12, 8.5),
    ("Banana", "1 medium", 118, 105, 1.3, 27, 0.4),
    ("Apple", "1 medium", 180, 95, 0.5, 25, 0.3),
    ("Mango", "1 cup sliced", 165, 100, 1.4, 25, 0.6),
    ("Orange / malta", "1 medium", 130, 62, 1.2, 15, 0.2),
    ("Dates (khajoor)", "3 pieces", 24, 67, 0.6, 18, 0.1),
    ("Samosa (aloo)", "1 piece", 80, 250, 4, 28, 14),
    ("Pakora", "5 pieces", 100, 280, 7, 26, 17),
    ("Chana chaat", "1 plate", 150, 210, 9, 30, 6),
    ("Fruit chaat", "1 bowl", 200, 150, 2, 35, 1),
    ("Peanuts", "1 handful", 30, 170, 7.7, 5, 14),
    ("Almonds", "10 nuts", 12, 70, 2.5, 2.6, 6),
    ("Gulab jamun", "1 piece", 50, 150, 2, 22, 6),
    ("Kheer", "1 bowl", 150, 220, 5, 32, 8),
    ("Suji halwa", "1 serving", 100, 300, 3, 40, 14),
    ("Salad (cucumber, tomato)", "1 plate", 100, 25, 1, 5, 0.2),
    ("Oats porridge with milk", "1 bowl", 250, 220, 9, 32, 6),
]

CF_DEFAULTS = {"cf_name": "", "cf_portion": "", "cf_grams": 100.0,
               "cf_kcal": 0.0, "cf_p": 0.0, "cf_c": 0.0, "cf_f": 0.0}

st.markdown(
    """
    <style>
    .block-container { max-width: 760px; padding-top: 1.5rem; }
    .stButton > button, .stDownloadButton > button {
        width: 100%; min-height: 3rem; font-size: 1.05rem; border-radius: 12px;
    }
    .stButton > button[kind="primary"] { background: #2E7D5B; border-color: #2E7D5B; color: #fff; }
    [data-testid="stMetricValue"] { font-size: 2.1rem; }
    .stTabs [data-baseweb="tab"] { font-size: 1.05rem; padding: 0.7rem 0.9rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


# ----------------------------------------------------------------------------
# Storage
# ----------------------------------------------------------------------------
def load_data():
    if DATA_FILE.exists():
        try:
            data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            data.setdefault("profile", None)
            data.setdefault("log", {})
            data.setdefault("custom_foods", [])
            return data
        except (json.JSONDecodeError, OSError):
            pass
    return {"profile": None, "log": {}, "custom_foods": []}


def save():
    try:
        DATA_FILE.write_text(json.dumps(st.session_state.data, indent=2), encoding="utf-8")
    except OSError:
        st.warning("Could not save to disk. Use the backup download in the Profile tab.")


def today():
    try:  # Pakistan time, so the day changes at local midnight
        return datetime.now(ZoneInfo("Asia/Karachi")).date()
    except Exception:
        return date.today()


def get_entries(d):
    return st.session_state.data["log"].get(d.isoformat(), [])


def totals(entries):
    t = {"kcal": 0.0, "p": 0.0, "c": 0.0, "f": 0.0}
    for e in entries:
        for k in t:
            t[k] += e[k] * e["servings"]
    return t


def all_foods():
    foods = {
        n: {"portion": po, "grams": g, "kcal": k, "p": p, "c": c, "f": f}
        for n, po, g, k, p, c, f in BUILTIN_FOODS
    }
    for cf in st.session_state.data["custom_foods"]:
        foods[f"{cf['name']} ★"] = cf
    return foods


# ----------------------------------------------------------------------------
# Targets: Mifflin-St Jeor with an activity factor
# ----------------------------------------------------------------------------
def calc_targets(p):
    """Return the daily targets, or None when no target should be given."""
    if p["age"] < 18 or p["pregnant"]:
        return None
    sex_term = 5 if p["sex"] == "Male" else -161
    bmr = 10 * p["weight"] + 6.25 * p["height_cm"] - 5 * p["age"] + sex_term
    factor = ACTIVITY[p["activity"]]
    tdee = bmr * factor
    adjust = GOALS[p["goal"]]
    raw = tdee + adjust
    floor = MIN_KCAL[p["sex"]]
    kcal = round(max(raw, floor))
    return {
        "bmr": bmr, "factor": factor, "tdee": tdee, "adjust": adjust, "raw": raw,
        "floor": floor, "floored": raw < floor, "kcal": kcal, "sex_term": sex_term,
        "protein": kcal * SPLIT["protein"] / 4,
        "carbs": kcal * SPLIT["carbs"] / 4,
        "fat": kcal * SPLIT["fat"] / 9,
    }


def no_target_message(p):
    if p["age"] < 18:
        return ("Calorie targets are not given to people under 18, because growing bodies "
                "have different needs. Please talk to a doctor or registered dietitian. "
                "You can still use this app to log what you eat.")
    return ("During pregnancy or breastfeeding, energy needs change and targets should come "
            "from a doctor or registered dietitian. You can still log your meals here.")


# ----------------------------------------------------------------------------
# Groq (free model) for AI tips
# ----------------------------------------------------------------------------
def ask_groq(system, user, json_mode=False):
    """Return (text, error). Never raises, so the app keeps working without AI."""
    try:
        key = st.secrets["GROQ_API_KEY"]
    except Exception:
        key = os.environ.get("GROQ_API_KEY")
    if not key:
        return None, "AI is not set up yet. Add GROQ_API_KEY in the app's Secrets."
    try:
        from groq import Groq
        client = Groq(api_key=key)
    except Exception:
        return None, "The Groq library is missing. Check requirements.txt."
    extra = {"response_format": {"type": "json_object"}} if json_mode else {}
    for model in GROQ_MODELS:
        try:
            r = client.chat.completions.create(
                model=model, temperature=0.3, max_tokens=500,
                messages=[{"role": "system", "content": system},
                          {"role": "user", "content": user}],
                **extra,
            )
            return r.choices[0].message.content.strip(), None
        except Exception:
            continue
    return None, "AI is busy or unavailable right now. Please try again in a minute."


SYSTEM_IDEAS = (
    "You are a kind nutrition helper for Pakistani home cooking. Never shame or scold. "
    "Suggest 3 short meal or snack ideas using common Pakistani foods, each with an "
    "approximate calorie count. Keep it under 120 words. You are not a doctor."
)
SYSTEM_FOOD = (
    "Estimate nutrition for ONE typical household portion of the food given. Reply with JSON only, "
    'using these keys: "portion" (text such as "1 katori"), "grams", "kcal", "protein", '
    '"carbs", "fat" (numbers).'
)


# ----------------------------------------------------------------------------
# Callbacks
# ----------------------------------------------------------------------------
def set_servings(eid, day_iso):
    new = st.session_state[f"s_{eid}"]
    for e in st.session_state.data["log"].get(day_iso, []):
        if e["id"] == eid:
            e["servings"] = float(new)
    save()


def delete_entry(eid, day_iso):
    log = st.session_state.data["log"]
    log[day_iso] = [e for e in log.get(day_iso, []) if e["id"] != eid]
    save()


def _num(value, cap):
    try:
        return max(0.0, min(float(value), cap))
    except (TypeError, ValueError):
        return 0.0


def ai_estimate():
    name = st.session_state.cf_name.strip()
    if not name:
        st.session_state.cf_msg = ("warning", "Type the food name first.")
        return
    text, err = ask_groq(SYSTEM_FOOD, f"Food: {name}", json_mode=True)
    if err:
        st.session_state.cf_msg = ("warning", err)
        return
    try:
        d = json.loads(text)
        st.session_state.cf_portion = str(d.get("portion", "1 serving"))[:60]
        st.session_state.cf_grams = _num(d.get("grams"), 2000)
        st.session_state.cf_kcal = _num(d.get("kcal"), 3000)
        st.session_state.cf_p = _num(d.get("protein"), 300)
        st.session_state.cf_c = _num(d.get("carbs"), 300)
        st.session_state.cf_f = _num(d.get("fat"), 300)
        st.session_state.cf_msg = ("info", "AI estimate filled in. Please check the numbers, then save.")
    except Exception:
        st.session_state.cf_msg = ("warning", "Could not read the AI answer. Please enter values by hand.")


def add_custom_food():
    s = st.session_state
    if not s.cf_name.strip() or s.cf_kcal <= 0:
        s.cf_msg = ("warning", "Add a name and calories first.")
        return
    s.data["custom_foods"].append({
        "name": s.cf_name.strip(), "portion": s.cf_portion.strip() or "1 serving",
        "grams": s.cf_grams, "kcal": s.cf_kcal, "p": s.cf_p, "c": s.cf_c, "f": s.cf_f,
    })
    save()
    for k, v in CF_DEFAULTS.items():
        s[k] = v
    s.cf_msg = ("success", "Food saved. You can now pick it in the Log tab.")


def delete_custom_food(index):
    st.session_state.data["custom_foods"].pop(index)
    save()


# ----------------------------------------------------------------------------
# Tabs
# ----------------------------------------------------------------------------
def log_tab():
    foods = all_foods()
    day = st.date_input("Date", value=today(), max_value=today())
    day_iso = day.isoformat()

    st.subheader("Add food")
    choice = st.selectbox(
        "Food (type to search)", list(foods),
        format_func=lambda n: f"{n}: {foods[n]['portion']}, {foods[n]['kcal']:.0f} kcal",
    )
    c1, c2 = st.columns(2)
    servings = c1.number_input("Servings", 0.25, 20.0, 1.0, 0.25)
    meal = c2.selectbox("Meal", MEALS)
    f = foods[choice]
    st.caption(
        f"{servings:g} × {f['portion']} ({f['grams']:.0f} g) = {f['kcal'] * servings:.0f} kcal. "
        f"Protein {f['p'] * servings:.0f} g, carbs {f['c'] * servings:.0f} g, fat {f['f'] * servings:.0f} g."
    )
    if st.button("Add to log", type="primary"):
        st.session_state.data["log"].setdefault(day_iso, []).append({
            "id": uuid.uuid4().hex[:8], "meal": meal, "food": choice, "portion": f["portion"],
            "servings": float(servings), "kcal": f["kcal"], "p": f["p"], "c": f["c"], "f": f["f"],
        })
        save()
        st.rerun()

    st.subheader("Today's log" if day == today() else f"Log for {day:%d %b %Y}")
    entries = get_entries(day)
    for m in MEALS:
        items = [e for e in entries if e["meal"] == m]
        sub = sum(e["kcal"] * e["servings"] for e in items)
        with st.expander(f"{MEAL_ICON[m]} {m}: {sub:.0f} kcal", expanded=bool(items)):
            if not items:
                st.caption("Nothing logged yet.")
            for e in items:
                st.markdown(f"**{e['food']}** ({e['portion']})")
                a, b, c = st.columns([2, 2, 1])
                a.number_input(
                    "Servings", 0.25, 20.0, float(e["servings"]), 0.25, key=f"s_{e['id']}",
                    on_change=set_servings, args=(e["id"], day_iso), label_visibility="collapsed",
                )
                b.markdown(f"{e['kcal'] * e['servings']:.0f} kcal")
                c.button("🗑️", key=f"d_{e['id']}", on_click=delete_entry,
                         args=(e["id"], day_iso), help="Delete this item")

    t = totals(entries)
    st.markdown(
        f"**Day total:** {t['kcal']:.0f} kcal. Protein {t['p']:.0f} g, "
        f"carbs {t['c']:.0f} g, fat {t['f']:.0f} g."
    )


def macro_bar(label, eaten, target):
    if target:
        st.write(f"**{label}**: {eaten:.0f} of {target:.0f} g")
        st.progress(min(eaten / target, 1.0))
    else:
        st.write(f"**{label}**: {eaten:.0f} g")


def dashboard_tab():
    p = st.session_state.data["profile"]
    t = calc_targets(p) if p else None
    now = today()
    tot = totals(get_entries(now))

    st.subheader("Today")
    c1, c2 = st.columns(2)
    c1.metric("Eaten", f"{tot['kcal']:.0f} kcal")
    remaining = None
    if t:
        remaining = t["kcal"] - tot["kcal"]
        if remaining >= 0:
            c2.metric("Remaining", f"{remaining:.0f} kcal")
        else:
            c2.metric("Above target by", f"{-remaining:.0f} kcal")
        st.progress(min(tot["kcal"] / t["kcal"], 1.0))
        st.caption(f"Daily target: {t['kcal']} kcal.")
        if remaining < 0:
            st.caption("That is okay. One day does not decide your progress, and tomorrow is a fresh start.")
    elif p:
        c2.metric("Target", "Not set")
        st.info(no_target_message(p))
    else:
        c2.metric("Target", "Not set")
        st.info("Fill in the Profile tab to see your daily target.")

    st.subheader("Macros")
    macro_bar("Protein", tot["p"], t["protein"] if t else None)
    macro_bar("Carbs", tot["c"], t["carbs"] if t else None)
    macro_bar("Fat", tot["f"], t["fat"] if t else None)

    st.subheader("Last 7 days")
    days = [now - timedelta(days=i) for i in range(6, -1, -1)]
    values = [totals(get_entries(d))["kcal"] for d in days]
    st.bar_chart(pd.DataFrame({"Calories": values}, index=pd.to_datetime(days)))
    logged = [v for v in values if v > 0]
    if logged:
        st.caption(f"Average on days you logged: {sum(logged) / len(logged):.0f} kcal.")
    else:
        st.caption("Log a few days of meals and your trend will show up here.")

    st.subheader("Meal ideas")
    if st.button("Get meal ideas for the rest of today"):
        left = max(remaining, 0) if remaining is not None else None
        if left is None:
            ask = "Suggest balanced Pakistani meal ideas for the rest of the day."
        elif left == 0:
            ask = "I have reached my calorie target today. Suggest one light, nourishing option if I am still hungry."
        else:
            ask = (f"I have about {left:.0f} kcal left today. Protein eaten so far is {tot['p']:.0f} g. "
                   "Suggest meal or snack ideas that fit.")
        with st.spinner("Thinking..."):
            text, err = ask_groq(SYSTEM_IDEAS, ask)
        st.session_state.ideas = text or err
    if st.session_state.get("ideas"):
        st.markdown(st.session_state.ideas)


def foods_tab():
    for k, v in CF_DEFAULTS.items():
        st.session_state.setdefault(k, v)

    st.subheader("Add your own food")
    st.text_input("Food name", key="cf_name", placeholder="e.g. Aloo tikki")
    st.text_input("Portion", key="cf_portion", placeholder="e.g. 1 piece")
    st.number_input("Grams per portion", 0.0, 2000.0, step=10.0, key="cf_grams")
    st.number_input("Calories (kcal)", 0.0, 3000.0, step=10.0, key="cf_kcal")
    a, b, c = st.columns(3)
    a.number_input("Protein (g)", 0.0, 300.0, step=1.0, key="cf_p")
    b.number_input("Carbs (g)", 0.0, 300.0, step=1.0, key="cf_c")
    c.number_input("Fat (g)", 0.0, 300.0, step=1.0, key="cf_f")

    st.button("Estimate with AI", on_click=ai_estimate,
              help="Type the food name, then let AI suggest numbers. Always double-check them.")
    st.button("Save food", type="primary", on_click=add_custom_food)

    msg = st.session_state.pop("cf_msg", None)
    if msg:
        getattr(st, msg[0])(msg[1])

    st.subheader("My foods")
    custom = st.session_state.data["custom_foods"]
    if not custom:
        st.caption("Foods you add will appear here.")
    for i, cf in enumerate(custom):
        x, y = st.columns([4, 1])
        x.markdown(f"**{cf['name']}** ({cf['portion']}): {cf['kcal']:.0f} kcal. "
                   f"P {cf['p']:.0f} g, C {cf['c']:.0f} g, F {cf['f']:.0f} g")
        y.button("🗑️", key=f"cdel_{i}", on_click=delete_custom_food, args=(i,),
                 help="Delete this food")


def explain_targets(p, t):
    st.subheader("How your target is worked out")
    st.markdown(
        f"**Step 1. Resting energy (Mifflin-St Jeor).** "
        f"10 × {p['weight']:g} kg + 6.25 × {p['height_cm']:.0f} cm − 5 × {p['age']} "
        f"{'+ 5' if t['sex_term'] > 0 else '− 161'} = **{t['bmr']:,.0f} kcal**. "
        "This is what your body uses at rest."
    )
    st.markdown(
        f"**Step 2. Activity.** {t['bmr']:,.0f} × {t['factor']} = **{t['tdee']:,.0f} kcal**. "
        "This is roughly what you use in a normal day."
    )
    if t["adjust"]:
        st.markdown(f"**Step 3. Goal.** {t['tdee']:,.0f} {t['adjust']:+d} = **{t['raw']:,.0f} kcal**.")
    else:
        st.markdown(f"**Step 3. Goal.** Maintaining weight, so no change: **{t['raw']:,.0f} kcal**.")
    if t["floored"]:
        st.warning(
            f"That is below the safe minimum of {t['floor']:,} kcal, so your target is set to "
            f"{t['floor']:,} kcal. If you want faster change, please speak to a doctor or dietitian."
        )
    st.success(
        f"**Daily target: {t['kcal']:,} kcal.** Macro guide: protein {t['protein']:.0f} g (20%), "
        f"carbs {t['carbs']:.0f} g (50%), fat {t['fat']:.0f} g (30%)."
    )


def profile_tab():
    data = st.session_state.data
    p = data["profile"] or DEFAULT_PROFILE
    st.subheader("Your profile")

    age = st.number_input("Age (years)", 1, 110, int(p["age"]))
    sex = st.radio("Sex (used in the equation)", ["Male", "Female"],
                   index=["Male", "Female"].index(p["sex"]), horizontal=True)
    unit = st.radio("Height unit", ["cm", "ft / in"], horizontal=True)
    if unit == "cm":
        height = st.number_input("Height (cm)", 100.0, 250.0, float(p["height_cm"]), 1.0)
    else:
        total_in = p["height_cm"] / 2.54
        c1, c2 = st.columns(2)
        ft = c1.number_input("Feet", 3, 8, int(total_in // 12))
        inch = c2.number_input("Inches", 0.0, 12.0, round(total_in % 12, 1), 0.5)
        height = (ft * 12 + inch) * 2.54
    weight = st.number_input("Weight (kg)", 20.0, 300.0, float(p["weight"]), 0.5)
    activity = st.selectbox("Activity level", list(ACTIVITY), index=list(ACTIVITY).index(p["activity"]))
    goal = st.selectbox("Goal", list(GOALS), index=list(GOALS).index(p["goal"]))
    pregnant = False
    if sex == "Female":
        pregnant = st.checkbox("I am pregnant or breastfeeding", value=bool(p["pregnant"]))

    if st.button("Save profile", type="primary"):
        data["profile"] = {"age": int(age), "sex": sex, "height_cm": float(height),
                           "weight": float(weight), "activity": activity, "goal": goal,
                           "pregnant": pregnant}
        save()
        st.session_state.flash = "Profile saved."
        st.rerun()

    saved = data["profile"]
    if saved:
        t = calc_targets(saved)
        if t:
            explain_targets(saved, t)
        else:
            st.info(no_target_message(saved))

    with st.expander("Backup and restore"):
        st.caption("Free hosting can reset saved files when the app restarts. "
                   "Download a backup now and then, and restore it here if needed.")
        st.download_button("Download backup", json.dumps(data, indent=2),
                           file_name="calorie-tracker-backup.json", mime="application/json")
        up = st.file_uploader("Restore from a backup file", type="json")
        if up and st.button("Restore this backup"):
            try:
                new = json.load(up)
                if not isinstance(new, dict) or not isinstance(new.get("log"), dict):
                    raise ValueError
                new.setdefault("profile", None)
                new.setdefault("custom_foods", [])
                st.session_state.data = new
                save()
                st.session_state.flash = "Backup restored."
                st.rerun()
            except Exception:
                st.error("That file is not a backup from this app.")


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
if "data" not in st.session_state:
    st.session_state.data = load_data()

st.title("🥗 Calorie Tracker")
st.caption("Made for everyday Pakistani meals. Numbers are estimates, not medical advice.")

flash = st.session_state.pop("flash", None)
if flash:
    st.success(flash)

tab_log, tab_dash, tab_foods, tab_profile = st.tabs(["Log", "Dashboard", "My foods", "Profile"])
with tab_log:
    log_tab()
with tab_dash:
    dashboard_tab()
with tab_foods:
    foods_tab()
with tab_profile:
    profile_tab()
