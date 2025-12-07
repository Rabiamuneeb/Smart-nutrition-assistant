import streamlit as st
import pandas as pd

# -------------------------------
# Load and normalize dataset
# -------------------------------
df = pd.read_csv("indianfood.csv")

df = df.rename(columns={
    "Dish Name": "food_name",
    "Calories (kcal)": "calories",
    "Protein (g)": "protein",
    "Carbohydrates (g)": "carbs",
    "Fats (g)": "fat",
    "Fibre (g)": "fiber",
    "Free Sugar (g)": "sugar",
    "Sodium (mg)": "sodium",
    "Calcium (mg)": "calcium",
    "Iron (mg)": "iron",
    "Vitamin C (mg)": "vitamin_c",
    "Folate (µg)": "folate"
})
df["food_name_lc"] = df["food_name"].str.lower()

# -------------------------------
# Sidebar: branding + models + personalization
# -------------------------------
st.sidebar.title("📊 SmartNutrition Assistant")
st.sidebar.write("👩‍💻 **Made by Rabia Muneeb**")

st.sidebar.subheader("🧍 Personalization")
age = st.sidebar.slider("Age", 2, 80, 25)
sex = st.sidebar.radio("Gender", ["Male", "Female"])
activity = st.sidebar.selectbox("Activity level", ["Sedentary", "Moderate", "Active"], index=1)

st.sidebar.subheader("⚙️ Available models")
st.sidebar.write("- Linear regression health score")
st.sidebar.write("- Healthy/Unhealthy classification")
model_choice = st.sidebar.radio("🔍 Choose model:", ("Linear Regression", "Classification", "Both"))

st.sidebar.subheader("📂 Dataset preview")
st.sidebar.dataframe(df[["food_name", "calories", "protein", "carbs", "fat"]].head(10))

# -------------------------------
# Main UI
# -------------------------------
st.title("🥗 SmartNutrition Assistant")
st.write("Type what you ate or drank. I’ll calculate totals, compare to your daily needs (personalized by age/sex/activity), and predict healthiness.")
st.write("👉 Format: <quantity> <food name> (units like cup, glass, plate, slice, bowl are allowed)")
st.write("👉 Examples: 2 chapati, 1 bowl dal, 1 cup tea, 1 plate rice, 2 bread slices, 1 glass juice")

user_input = st.text_input("🍽️ Enter your foods with quantities:")

# -------------------------------
# Units + vocabulary mapping
# -------------------------------
units = ["cup", "glass", "plate", "slice", "bowl", "bottle"]
def normalize_plural_units(token: str):
    return (token
            .replace("slices", "slice")
            .replace("bowls", "bowl")
            .replace("cups", "cup")
            .replace("plates", "plate")
            .replace("glasses", "glass")
            .replace("bottles", "bottle"))

def strip_leading_unit(token: str):
    parts = token.split()
    if parts and parts[0] in units and len(parts) > 1:
        return " ".join(parts[1:])
    return token

def canonical_food_token(token: str):
    t = token.strip().lower()
    t = normalize_plural_units(t)
    t = strip_leading_unit(t)
    return t

# Expanded synonyms → dataset names
food_map = {
    # staples
    "chapati": "Chapati/Roti", "roti": "Chapati/Roti", "chaptti": "Chapati/Roti", "chapti": "Chapati/Roti",
    "paratha": "Plain parantha/paratha", "parantha": "Plain parantha/paratha",
    "rice": "Boiled rice (Uble chawal)", "biryani": "Mutton biryani/biriyani",
    # dals
    "dal": "Washed moong dal (Dhuli moong ki dal)", "moong dal": "Washed moong dal (Dhuli moong ki dal)",
    "masoor dal": "Whole masoor (Masoor ki dal)", "urad dal": "Washed urad dal (Dhuli urad ki dal)",
    "rajma": "Kidney bean curry (Rajmah curry)",
    # drinks
    "tea": "Hot tea (Garam Chai)", "chai": "Hot tea (Garam Chai)",
    "sugar free tea": "Hot tea (Garam Chai)", "black tea": "Hot tea (Garam Chai)",
    "coffee": "Steeped hot coffee", "iced tea": "Iced tea",
    "juice": "Fruit Punch (with fresh juices)", "lemonade": "Lemonade",
    "lassi": "Sweet Lassi (Meethi lassi)", "salted lassi": "Lassi (salted)",
    "milk": "Milk cake",  # proxy item in dataset
    # proteins
    "egg": "Boiled egg (Ubla anda)", "omelette": "Plain omelette/omlet",
    "paneer": "Paneer curry", "shahi paneer": "Shahi paneer", "matar paneer": "Pea paneer curry (Matar paneer)",
    "chicken": "Chicken curry", "fish": "Fish curry (Machli curry)",
    "fish curry": "Fish curry (Machli curry)", "fried fish": "Fried fish (Indian style) (Tali hui machli)",
    "tandoori fish": "Tandoori fish", "fish tikka": "Fish tikka", "tomato fish": "Tomato fish",
    # veggies / curries
    "vegetable curry": "Potato cauliflower (Aloo gobhi)", "aloo gobi": "Potato cauliflower (Aloo gobhi)",
    "mixed veg": "Mixed vegetable curry", "chana masala": "Chickpea curry (Chhole/chana)",
    # snacks
    "samosa": "Potato samosa (Aloo ka samosa)", "pakora": "Onion pakora/pakoda (Pyaaz ke pakode)",
    "poha": "Vegetable poha", "idli": "Idli", "dosa": "Plain dosa", "upma": "Semolina upma",
    "bread": "Bread pakora/pakoda", "sandwich": "Club sandwich",
    # fruits / desserts
    "fruit salad": "Fruit salad (Phalon ka salaad)", "apple": "Stewed apple", "banana": "Banana milkshake (Kele milkshake)",
    "chocolate": "Chocolate ice cream", "chocholate": "Chocolate ice cream",
    "gulab jamun": "Gulab Jamun with khoya", "kheer": "Rice kheer/pudding",
}

# -------------------------------
# Personalized RDI targets
# -------------------------------
def base_calorie_target(age: int, Gender: str) -> int:
    # Moderate baseline by age/Gender
    if Gender == "Male":
        if age <= 3: return 1200
        elif age <= 8: return 1600
        elif age <= 13: return 2000
        elif age <= 18: return 2600
        elif age <= 30: return 2800
        elif age <= 50: return 2600
        else: return 2200
    else:  # Female
        if age <= 3: return 1100
        elif age <= 8: return 1400
        elif age <= 13: return 1800
        elif age <= 18: return 2000
        elif age <= 30: return 2200
        elif age <= 50: return 2000
        else: return 1800

def adjust_for_activity(cal: int, level: str) -> int:
    if level == "Sedentary": return int(cal * 0.9)
    if level == "Active": return int(cal * 1.1)
    return cal  # Moderate

calorie_target = adjust_for_activity(base_calorie_target(age, sex), activity)

RDI = {
    "calories": float(calorie_target),
    "protein": 50.0,
    "carbs": 275.0,
    "fat": 70.0,
    "fiber": 30.0,
    "sugar": 50.0
}

# -------------------------------
# Helper: find dataset match
# -------------------------------
def match_food(query: str):
    base = canonical_food_token(query)
    mapped = food_map.get(base, base)

    # Try mapped term
    m = df[df["food_name_lc"].str.contains(mapped.lower(), na=False)]
    if not m.empty:
        return m.iloc[0], base

    # Fallback: try raw base term
    m2 = df[df["food_name_lc"].str.contains(base, na=False)]
    if not m2.empty:
        return m2.iloc[0], base

    return None, base

# -------------------------------
# Processing input and results
# -------------------------------
if user_input:
    items = [x.strip() for x in user_input.split(",") if x.strip()]
    totals = {k: 0.0 for k in ["calories", "protein", "carbs", "fat", "fiber", "sugar"]}
    unmatched = []

    for item in items:
        # Parse quantity and food; default qty=1 if no number
        parts = item.split(" ", 1)
        if len(parts) == 2 and parts[0].replace(".", "", 1).isdigit():
            qty = float(parts[0])
            food = parts[1]
        else:
            qty = 1.0
            food = item

        row, base_token = match_food(food)
        if row is None:
            unmatched.append(food.strip())
            continue

        # Sugar-free overrides (e.g., sugar free tea, black tea)
        override_sugar_zero = base_token in ["sugar free tea", "black tea"]

        for k in totals.keys():
            value = row.get(k, 0.0)
            if pd.isna(value):
                value = 0.0
            if k == "sugar" and override_sugar_zero:
                value = 0.0
            totals[k] += float(value) * qty

    # Feedback on unmatched items
    if unmatched:
        st.warning("Could not match: " + ", ".join([f"'{x}'" for x in unmatched]))

    # Summary metrics
    st.subheader("✅ Nutrition summary")
    c1, c2, c3 = st.columns(3)
    c1.metric("Calories", f"{totals['calories']:.1f} kcal")
    c2.metric("Protein", f"{totals['protein']:.1f} g")
    c3.metric("Carbs", f"{totals['carbs']:.1f} g")
    c4, c5, c6 = st.columns(3)
    c4.metric("Fat", f"{totals['fat']:.1f} g")
    c5.metric("Fiber", f"{totals['fiber']:.1f} g")
    c6.metric("Sugar", f"{totals['sugar']:.1f} g")

    # RDI comparison + fulfillment verdict
    st.subheader("📊 Daily intake comparison")
    st.write(f"Personalized target for {sex}, age {age}, {activity.lower()} activity.")
    fulfilled = {}
    for k, target in RDI.items():
        actual = totals[k]
        pct = (actual / target * 100.0) if target > 0 else 0.0
        fulfilled[k] = actual >= target if k != "sugar" else actual <= target  # sugar is upper-bound
        st.write(f"- **{k.capitalize()}:** {actual:.1f} vs {target:.0f} ({pct:.1f}% of target)")

    # Calorie fulfillment summary
    cal_fulfilled = totals["calories"] >= RDI["calories"]
    st.info(f"🎯 Daily calories {'fulfilled' if cal_fulfilled else 'not fulfilled'} ({totals['calories']:.0f} / {RDI['calories']:.0f})")

    # -------------------------------
    # Models
    # -------------------------------
    if model_choice in ("Linear Regression", "Both"):
        # Interpretable score: reward protein/fiber, penalize sugar/fat
        health_score = (
            totals["protein"] * 4.0 +
            totals["fiber"] * 3.0 -
            totals["sugar"] * 2.0 -
            totals["fat"] * 1.5
        )
        st.subheader("📈 Linear regression health score")
        st.write(f"Estimated health score: **{health_score:.2f}** (higher is better)")

    if model_choice in ("Classification", "Both"):
        # Rule-based classification aligned to RDI guidance:
        # Healthy if fiber >= 25g, sugar <= 50g, fat <= 70g, and calories near personal target (±25%)
        lower_cal = RDI["calories"] * 0.75
        upper_cal = RDI["calories"] * 1.25
        healthy_rules = [
            totals["fiber"] >= 25.0,
            totals["sugar"] <= 50.0,
            totals["fat"] <= 70.0,
            lower_cal <= totals["calories"] <= upper_cal
        ]
        is_healthy = all(healthy_rules)
        st.subheader("🧮 Classification prediction")
        st.write(f"Prediction: **{'Healthy ✅' if is_healthy else 'Unhealthy ❌'}**")

        reasons = []
        if totals["fiber"] < 25.0: reasons.append("low fiber")
        if totals["sugar"] > 50.0: reasons.append("high sugar")
        if totals["fat"] > 70.0: reasons.append("high fat")
        if totals["calories"] < lower_cal: reasons.append("too few calories for your target")
        if totals["calories"] > upper_cal: reasons.append("too many calories for your target")
        if reasons:
            st.write("Why: " + ", ".join(reasons))

# Footer guidance
st.write("---")
st.write("Tip: Start with a number, then the food. Units like cup/glass/plate/slice/bowl are okay.")
st.write("Examples: 2 chapati, 1 bowl dal, 1 cup tea, 1 plate rice, 2 bread slices, 1 glass juice, 1 fish curry, 1 sugar free tea")