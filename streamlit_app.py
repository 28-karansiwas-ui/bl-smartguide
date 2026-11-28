import html
import os
import re
from pathlib import Path
from urllib.parse import quote_plus

import pandas as pd
import requests
import streamlit as st
from openai import OpenAI
import base64

# ================================================================
# B+L SMARTGUIDE — OpenRouter free-model Streamlit app
# Database: bausch_lomb_chatbot_knowledge_base.xlsx
# Model default: google/gemma-4-31b-it:free (text + image input)
# ================================================================

st.set_page_config(
    page_title="B+L SmartGuide",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------- Original HTML-inspired styling ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root{--ink:#122542;--blue:#2465f5;--muted:#71829a;--line:#e2e9f4;--bg:#f5f8fd}
html,body,[data-testid="stAppViewContainer"]{background:var(--bg);color:var(--ink);font-family:'DM Sans',sans-serif}
[data-testid="stHeader"]{background:rgba(245,248,253,.94)}
.block-container{max-width:1320px;padding:1rem clamp(1rem,4vw,3.4rem) 4rem}
.brandbar{background:#fff;border-bottom:1px solid var(--line);display:flex;align-items:center;justify-content:space-between;padding:14px 20px;gap:16px;border-radius:0 0 18px 18px;margin-bottom:24px}
.brandleft{display:flex;gap:12px;align-items:center}
.brandmark{width:48px;height:48px;border-radius:16px;background:linear-gradient(145deg,#4182ff,#174fd0);display:grid;place-items:center;color:white;font-size:23px;box-shadow:0 10px 25px #2465f533}
.brandname{font:800 20px Manrope,sans-serif;color:#122542}
.tagline{font-size:10px;letter-spacing:2px;color:#8594ab;font-weight:700;text-transform:uppercase}
.navpill{font-size:11px;letter-spacing:.6px;color:#225bd6;background:#f7faff;border:1px solid #e1e9f6;padding:9px 13px;border-radius:22px;font-weight:800}
.kicker{color:var(--blue);font-size:12px;font-weight:800;letter-spacing:2px;text-transform:uppercase}
h1{font:800 clamp(42px,6vw,76px)/1.04 Manrope,sans-serif;letter-spacing:-3px;color:var(--ink);margin:18px 0}
h1 span{color:var(--blue)}
.lead{font-size:18px;color:var(--muted);line-height:1.7;max-width:650px}
.heroart{min-height:320px;border-radius:32px;background:linear-gradient(135deg,#e7efff,#f1edff,#e1f7ef);display:grid;place-items:center;padding:26px}
.glass{background:#fffffff0;border:1px solid white;border-radius:25px;padding:28px;max-width:410px;box-shadow:0 25px 60px #1d3f7020}
.glass small{color:#8190a8;font-weight:800;letter-spacing:1px}
.glass h2{font:700 25px Manrope,sans-serif;margin:22px 0 9px;color:var(--ink)}
.glass p{color:var(--muted);line-height:1.5}
h2.section{font:800 30px Manrope,sans-serif;letter-spacing:-1px;margin:8px 0;color:var(--ink)}
.sub{color:var(--muted);margin:0 0 24px}
.tile,.quickbox,.chatbox,.rxbox{background:white;border:1px solid var(--line);border-radius:21px;padding:22px;box-shadow:0 8px 24px #0d2b5010}
.tile h3,.quickbox h3,.rxbox h3{font:700 18px Manrope,sans-serif;margin:0 0 8px;color:var(--ink)}
.tile p,.rxbox p{font-size:14px;color:var(--muted);line-height:1.55}
.tile .ico{font-size:26px;margin-bottom:13px}
.locator{background:linear-gradient(135deg,#eaf1ff,#f5f2ff);border:1px solid #dbe7ff;border-radius:24px;padding:25px}
.chatbox{padding:0;overflow:hidden}
.chathead{padding:18px;border-bottom:1px solid var(--line);display:flex;gap:12px;align-items:center;background:white}
.dot{width:10px;height:10px;background:#34bd8d;border-radius:50%;box-shadow:0 0 0 5px #e2f8ef}
.chathead small{display:block;color:#8a99ae;margin-top:3px}
.chatmessages{padding:20px;max-height:500px;overflow-y:auto;background:linear-gradient(#fff,#fbfdff)}
.msg{max-width:88%;white-space:pre-wrap;line-height:1.55;font-size:14px;padding:13px 15px;border-radius:16px;margin-bottom:13px}
.bot{background:#eff5ff;border:1px solid #dbe8ff;border-top-left-radius:5px;color:#122542}
.user{margin-left:auto;color:white;background:linear-gradient(135deg,#2465f5,#4b83ff);border-top-right-radius:5px}
.productcard{border:1px solid var(--line);border-radius:16px;padding:15px;background:white;margin:10px 0;box-shadow:0 4px 15px #102c4e08}
.productcard strong{display:block;margin-bottom:6px;color:#122542}
.productcard p{color:var(--muted);font-size:13px;line-height:1.5;margin:8px 0}
.smallnote{color:#8392a7;font-size:11px}
.warning{background:#fff5e7;color:#835a1c;border:1px solid #f4dfbc;padding:12px;border-radius:12px;font-size:12px;line-height:1.5;margin-top:14px}
.uploadarea{border:1.5px dashed #a8c1f6;background:#f9fbff;border-radius:16px;padding:20px;text-align:center}
div.stButton>button{border-radius:13px;font-weight:800;min-height:42px}
div[data-testid="stForm"]{border:0;padding:0}
footer{background:white;border-top:1px solid var(--line);padding:24px 5%;color:#8493a8;font-size:12px}
@media(max-width:900px){h1{letter-spacing:-1.7px}.brandbar{flex-wrap:wrap}}
</style>
""", unsafe_allow_html=True)

# ---------- Secrets / OpenRouter client ----------
def secret(name: str, default: str = "") -> str:
    try:
        value = st.secrets.get(name, default)
        if value:
            return str(value)
    except Exception:
        pass
    return os.getenv(name, default)

OPENROUTER_API_KEY = secret("OPENROUTER_API_KEY")
OPENROUTER_MODEL = secret("OPENROUTER_MODEL", "google/gemma-4-31b-it:free")
GOOGLE_MAPS_API_KEY = secret("GOOGLE_MAPS_API_KEY")
ai_client = OpenAI(
    api_key=OPENROUTER_API_KEY,
    base_url="https://openrouter.ai/api/v1",
) if OPENROUTER_API_KEY else None

# ---------- Load the exact supplied workbook ----------
DB_PATH = Path(__file__).with_name("bausch_lomb_chatbot_knowledge_base.xlsx")

@st.cache_data(show_spinner=False)
def load_workbook(path: str):
    xls = pd.ExcelFile(path)
    data = {}
    for sheet in xls.sheet_names:
        data[sheet] = pd.read_excel(xls, sheet_name=sheet).fillna("")
    return data

try:
    DB = load_workbook(str(DB_PATH))
    DB_ERROR = ""
except Exception as exc:
    DB = {}
    DB_ERROR = str(exc)

PRODUCTS = DB.get("Product Catalog", pd.DataFrame())
FAQS = DB.get("Synthetic FAQ", pd.DataFrame())
ROUTES = DB.get("Intent Routing", pd.DataFrame())
RULES = DB.get("Chatbot Response Rules", pd.DataFrame())
LINKS = DB.get("Official Link Register", pd.DataFrame())

# ---------- Retrieval: find grounded workbook rows ----------
STOPWORDS = {
    "what","which","where","when","does","do","the","is","are","for","and","with",
    "about","tell","me","please","can","you","have","has","how","used","use","need",
    "want","some","from","that","this","into","someone","who","a","an","of","to","my"
}

def tokens(text):
    return {w for w in re.findall(r"[a-z0-9]+", str(text).lower()) if len(w) > 2 and w not in STOPWORDS}

def row_text(row, fields):
    return " ".join(str(row.get(c, "")) for c in fields if c in row.index)

def retrieve_products(query, limit=5):
    if PRODUCTS.empty:
        return []
    q = query.lower()
    qt = tokens(q)
    scored = []
    fields = [
        "Product_Name", "Product_Family", "Product_Type", "Use_Category",
        "Replacement_or_Format", "Key_Description", "Key_Features",
        "Customer_Search_Terms", "Chatbot_Short_Answer"
    ]
    for _, row in PRODUCTS.iterrows():
        content = row_text(row, fields)
        rt = tokens(content)
        score = len(qt & rt)
        name = str(row.get("Product_Name", "")).strip().lower()
        search_terms = str(row.get("Customer_Search_Terms", "")).lower()
        if name and name in q:
            score += 15
        if search_terms:
            for term in [x.strip() for x in search_terms.split(",") if x.strip()]:
                if term and term in q:
                    score += 5
        # Slightly weight product name/type and use-case matches.
        score += 2 * len(qt & tokens(str(row.get("Product_Name", ""))))
        score += 2 * len(qt & tokens(str(row.get("Use_Category", ""))))
        if score > 0:
            scored.append((score, row.to_dict()))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [r for _, r in scored[:limit]]

def retrieve_faqs(query, limit=3):
    if FAQS.empty:
        return []
    qt = tokens(query)
    scored = []
    for _, row in FAQS.iterrows():
        content = row_text(row, ["Intent", "User_Question_Synthetic", "Answer_Template", "Entities_or_Product_IDs"])
        score = len(qt & tokens(content))
        if score:
            scored.append((score, row.to_dict()))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [r for _, r in scored[:limit]]

def retrieve_routes(query, limit=2):
    if ROUTES.empty:
        return []
    q = query.lower()
    scored = []
    for _, row in ROUTES.iterrows():
        triggers = str(row.get("Trigger_Keywords_or_Phrases", "")).lower()
        terms = [x.strip() for x in re.split(r"[;,]", triggers) if x.strip()]
        score = sum(3 if t in q else 0 for t in terms)
        if score:
            scored.append((score, row.to_dict()))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [r for _, r in scored[:limit]]

def format_context(product_rows, faq_rows, route_rows):
    product_context = []
    for p in product_rows:
        product_context.append({
            "Product_ID": p.get("Product_ID", ""),
            "Product_Name": p.get("Product_Name", ""),
            "Product_Family": p.get("Product_Family", ""),
            "Product_Type": p.get("Product_Type", ""),
            "Use_Category": p.get("Use_Category", ""),
            "Replacement_or_Format": p.get("Replacement_or_Format", ""),
            "Key_Description": p.get("Key_Description", ""),
            "Key_Features": p.get("Key_Features", ""),
            "Official_Product_URL": p.get("Official_Product_URL", ""),
            "Chatbot_Short_Answer": p.get("Chatbot_Short_Answer", ""),
            "Safety_or_Qualification": p.get("Safety_or_Qualification", ""),
        })
    faq_context = [{
        "Intent": f.get("Intent", ""),
        "Question": f.get("User_Question_Synthetic", ""),
        "Answer_Template": f.get("Answer_Template", ""),
        "Safety_Boundary": f.get("Safety_Boundary", ""),
        "Data_Status": f.get("Data_Status", ""),
    } for f in faq_rows]
    route_context = [{
        "Intent_Name": r.get("Intent_Name", ""),
        "Response_Action": r.get("Response_Action", ""),
        "Clarifying_Question": r.get("Clarifying_Question", ""),
        "Fallback": r.get("Fallback", ""),
    } for r in route_rows]
    return product_context, faq_context, route_context

# ---------- Safety boundaries ----------
URGENT_PHRASES = [
    "sudden vision loss", "sudden loss of vision", "chemical splash",
    "chemical in my eye", "severe eye pain", "eye injury", "flashes",
    "new floaters", "curtain over vision", "sudden blurred vision"
]
SYMPTOM_TERMS = [
    "red eye", "redness", "itchy", "itching", "eye pain", "burning",
    "discharge", "infection", "dry eye", "dryness", "swollen eyelid",
    "blurred vision", "blurry vision", "irritation", "sore eye"
]

def safety_classification(query):
    q = query.lower()
    urgent = any(term in q for term in URGENT_PHRASES)
    symptom = any(term in q for term in SYMPTOM_TERMS)
    return urgent, symptom

SYSTEM_INSTRUCTIONS = """
You are B+L SmartGuide, a helpful consumer product-information assistant for India.
The supplied workbook is the only trusted source for Bausch + Lomb product facts.
Use only the retrieved workbook records for product names, product descriptions, features,
formats and URLs. Never invent products, specifications, prices, stock, retailer authorisation,
medical benefits or links. If the database does not support an answer, say that clearly.
Generate a fresh answer in natural, simple language; do not merely copy a FAQ template.
Keep the answer concise: normally 2-5 sentences or a few short bullets.
You may explain general contact-lens terminology, but distinguish general information from
claims in the workbook.

SAFETY:
Do not diagnose, prescribe, select lens power, base curve, diameter, cylinder, axis, add power,
replacement schedule or fit. Do not claim a product treats an eye disease or symptom.
Do not recommend a lens-care solution to treat eye symptoms. If the user describes symptoms,
advise an eye-care professional and do not suggest a product as a remedy.
For sudden vision loss/change, severe pain, injury, chemical exposure, flashes/floaters or a
curtain-like shadow, advise urgent in-person eye care.
Prescription images are for explaining clearly visible terminology only. Never convert spectacle
prescription to contact-lens power or choose a B+L product based on prescription values.
"""

def generate_answer(query, product_context, faq_context, route_context):
    urgent, symptom = safety_classification(query)
    if not ai_client:
        return (
            "AI is not connected yet. Add OPENROUTER_API_KEY in Streamlit Secrets to enable "
            "AI-generated answers. Your product database has loaded successfully."
        )
    payload = {
        "customer_question": query,
        "retrieved_product_records": product_context,
        "retrieved_faq_reference_rows": faq_context,
        "retrieved_intent_routing_rows": route_context,
        "answer_requirements": [
            "Answer the customer's actual question directly.",
            "Use only the supplied product records for B+L product claims.",
            "If useful, name the matching products and explain their database-supported purpose.",
            "Do not list irrelevant products just to fill space.",
            "Do not expose internal retrieval or routing details.",
            "If no record is relevant, say the workbook does not contain enough information.",
            "Keep answer below 110 words."
        ],
        "safety_flags": {"possible_urgent_symptom": urgent, "possible_eye_symptom": symptom}
    }
    response = ai_client.chat.completions.create(
        model=OPENROUTER_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_INSTRUCTIONS},
            {"role": "user", "content": "WORKBOOK CONTEXT AND QUESTION:\n" + json_dumps(payload)},
        ],
        temperature=0.25,
        max_tokens=350,
    )
    answer = (response.choices[0].message.content or "").strip()
    if not answer:
        raise RuntimeError("The AI provider returned an empty answer.")
    return answer

def json_dumps(obj):
    import json
    return json.dumps(obj, ensure_ascii=False, indent=2, default=str)

def safe_url(value):
    value = str(value or "").strip()
    return value if value.startswith("https://") else ""

def show_product_cards(rows, allow_products=True):
    if not rows or not allow_products:
        return
    st.markdown("**Related Bausch + Lomb products in your database**")
    for p in rows:
        name = html.escape(str(p.get("Product_Name", "B+L product")))
        desc = html.escape(str(p.get("Chatbot_Short_Answer", "") or p.get("Key_Description", "")))
        use = html.escape(str(p.get("Use_Category", "")))
        fmt = html.escape(str(p.get("Replacement_or_Format", "")))
        url = safe_url(p.get("Official_Product_URL", ""))
        st.markdown(
            f'<div class="productcard"><strong>{name}</strong>'
            f'<div class="smallnote">{use} · {fmt}</div><p>{desc}</p>'
            + (f'<a href="{html.escape(url, quote=True)}" target="_blank">View official product information ↗</a>' if url else "")
            + '</div>',
            unsafe_allow_html=True
        )

# ---------- Session state ----------
if "page" not in st.session_state:
    st.session_state.page = "Explore"
if "chat_history" not in st.session_state:
    st.session_state.chat_history = [{
        "role": "bot",
        "text": "Hi! I can help you explore B+L contact lenses, lens-care products and official product information. You can also use the Prescription Companion or find an offline store. What would you like to know?",
        "products": [],
        "show_products": False,
    }]
if "rx_guide" not in st.session_state:
    st.session_state.rx_guide = ""
if "last_store_results" not in st.session_state:
    st.session_state.last_store_results = None

def ask_smartguide(question):
    question = question.strip()
    if not question:
        return
    p_rows = retrieve_products(question, limit=5)
    f_rows = retrieve_faqs(question, limit=3)
    r_rows = retrieve_routes(question, limit=2)
    p_ctx, f_ctx, r_ctx = format_context(p_rows, f_rows, r_rows)
    urgent, symptom = safety_classification(question)
    try:
        with st.spinner("SmartGuide is preparing an answer…"):
            answer = generate_answer(question, p_ctx, f_ctx, r_ctx)
    except Exception as exc:
        answer = (
            "I couldn't generate an AI response just now. Please try again in a moment. "
            f"Technical detail: {str(exc)[:220]}"
        )
    st.session_state.chat_history.append({
        "role": "user", "text": question, "products": [], "show_products": False
    })
    st.session_state.chat_history.append({
        "role": "bot", "text": answer,
        "products": p_rows,
        "show_products": bool(p_rows) and not symptom and not urgent,
    })

# ---------- Header / navigation ----------
st.markdown("""
<div class="brandbar">
  <div class="brandleft">
    <div class="brandmark">✦</div>
    <div><div class="brandname">B+L SMARTGUIDE</div>
    <div class="tagline">YOUR LENS JOURNEY, MADE CLEARER</div></div>
  </div>
  <div class="navpill">AI PRODUCT INFORMATION · INDIA</div>
</div>
""", unsafe_allow_html=True)

nav1, nav2, nav3 = st.columns(3)
if nav1.button("Explore", use_container_width=True):
    st.session_state.page = "Explore"
if nav2.button("Prescription companion", key="nav_prescription", use_container_width=True):
    st.session_state.page = "Prescription"
if nav3.button("Ask SmartGuide", use_container_width=True):
    st.session_state.page = "Chat"

if DB_ERROR:
    st.error("The Excel knowledge base could not be loaded: " + DB_ERROR)
elif PRODUCTS.empty:
    st.warning("The workbook loaded, but the Product Catalog sheet is empty.")

# ---------- Explore ----------
if st.session_state.page == "Explore":
    left, right = st.columns([1.05, .95], gap="large", vertical_alignment="center")
    with left:
        st.markdown('<div class="kicker">A CLEARER WAY TO NAVIGATE EYE-CARE INFORMATION</div>', unsafe_allow_html=True)
        st.markdown('<h1>Better questions.<br><span>Clearer next steps.</span></h1>', unsafe_allow_html=True)
        st.markdown('<p class="lead">Explore lens basics, understand product information and prepare for an informed conversation with your eye-care professional.</p>', unsafe_allow_html=True)
        a, b = st.columns(2)
        if a.button("Talk to SmartGuide ↗", type="primary", use_container_width=True):
            st.session_state.page = "Chat"; st.rerun()
        if b.button("Prescription companion", key="hero_prescription", use_container_width=True):
            st.session_state.page = "Prescription"; st.rerun()
    with right:
        st.markdown("""<div class="heroart"><div class="glass">
        <small>SMARTGUIDE / PERSONAL LEARNING</small>
        <h2>Your lens journey,<br>one clear step at a time.</h2>
        <p>Understand the information. Know what to ask. Find the next step with professional guidance.</p>
        </div></div>""", unsafe_allow_html=True)

    st.markdown('<h2 class="section">What can we help you with?</h2><p class="sub">Choose a path to begin.</p>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        st.markdown('<div class="tile"><div class="ico">✦</div><h3>Explore lens basics</h3><p>Learn about lens categories and terminology.</p></div>', unsafe_allow_html=True)
        if st.button("Explore ↗", key="lens", use_container_width=True):
            st.session_state.suggested_question = "What are the different types of contact lenses?"
            st.session_state.page = "Chat"; st.rerun()
    with c2:
        st.markdown('<div class="tile"><div class="ico">◈</div><h3>Product discovery</h3><p>Find official Bausch + Lomb product information and links.</p></div>', unsafe_allow_html=True)
        if st.button("Explore products ↗", key="products", use_container_width=True):
            st.session_state.suggested_question = "Tell me about Biotrue Multi-Purpose Solution"
            st.session_state.page = "Chat"; st.rerun()
    with c3:
        st.markdown('<div class="tile"><div class="ico">▱</div><h3>Prescription companion</h3><p>Understand visible prescription terms and prepare questions.</p></div>', unsafe_allow_html=True)
        if st.button("Open companion ↗", key="prescription", use_container_width=True):
            st.session_state.page = "Prescription"; st.rerun()

    # Store locator is part of the Explore landing page, as in supplied HTML.
    st.markdown('<h2 class="section">Find an offline store</h2><p class="sub">Connect product discovery with the optical retail journey.</p>', unsafe_allow_html=True)
    st.markdown('<div class="locator"><b>Search Bausch + Lomb optical retailers near a PIN code or area.</b><p class="smallnote">A live Google Maps search opens in a new tab. Listings are supplied by Google Maps and are not proof of B+L authorisation.</p></div>', unsafe_allow_html=True)
    with st.form("store_form"):
        loc_col, button_col = st.columns([4, 1])
        with loc_col:
            location_input = st.text_input("PIN code, city or area", placeholder="e.g. 121001 or Connaught Place, Delhi")
        with button_col:
            store_submit = st.form_submit_button("Find stores ↗", type="primary", use_container_width=True)
    if store_submit:
        raw = location_input.strip()
        if not raw:
            st.warning("Enter a six-digit PIN code, city or area.")
        elif raw.isdigit() and len(raw) != 6:
            st.warning("Indian PIN codes contain six digits.")
        else:
            resolved = raw
            if re.fullmatch(r"\d{6}", raw):
                try:
                    postal = requests.get(f"https://api.postalpincode.in/pincode/{raw}", timeout=10)
                    postal.raise_for_status()
                    pdata = postal.json()
                    if pdata and pdata[0].get("Status") == "Success" and pdata[0].get("PostOffice"):
                        offices = pdata[0]["PostOffice"]
                        first = offices[0]
                        resolved = ", ".join(filter(None, [
                            first.get("Name"), first.get("District"),
                            first.get("State"), "India"
                        ]))
                        st.success(f"PIN code {raw}: {resolved}")
                    else:
                        st.info("PIN code details could not be resolved. Searching Google Maps using the PIN code.")
                except Exception:
                    st.info("Could not resolve the PIN code automatically. Searching Google Maps using the PIN code.")
            maps_query = f"Bausch and Lomb optical store near {resolved}, India"
            maps_url = "https://www.google.com/maps/search/?api=1&query=" + quote_plus(maps_query)
            st.markdown(f"**[Open B+L store results in Google Maps ↗]({maps_url})**")
            st.caption("Google Maps will show businesses matching this search. Confirm the retailer directly before visiting.")
            if GOOGLE_MAPS_API_KEY:
                try:
                    places_response = requests.post(
                        "https://places.googleapis.com/v1/places:searchText",
                        headers={
                            "Content-Type": "application/json",
                            "X-Goog-Api-Key": GOOGLE_MAPS_API_KEY,
                            "X-Goog-FieldMask": (
                                "places.id,places.displayName,places.formattedAddress,"
                                "places.rating,places.googleMapsUri,places.websiteUri,"
                                "places.nationalPhoneNumber"
                            ),
                        },
                        json={"textQuery": maps_query, "pageSize": 8},
                        timeout=15,
                    )
                    places_response.raise_for_status()
                    places = places_response.json().get("places", [])
                    if places:
                        st.markdown("**Matching Google Maps business listings**")
                        for place in places:
                            place_name = place.get("displayName", {}).get("text", "Business listing")
                            address = place.get("formattedAddress", "Address not available")
                            rating = place.get("rating")
                            phone = place.get("nationalPhoneNumber")
                            maps_place = place.get("googleMapsUri")
                            st.markdown(f"**{html.escape(place_name)}**")
                            st.write(address)
                            details = []
                            if rating is not None:
                                details.append(f"Google rating: {rating}/5")
                            if phone:
                                details.append(f"Phone: {phone}")
                            if details:
                                st.caption(" · ".join(details))
                            if maps_place:
                                st.markdown(f"[Open this listing in Google Maps ↗]({maps_place})")
                            st.divider()
                        st.caption(
                            "These are Google Maps search matches, not verified B+L-authorised retailers. "
                            "Call the business to confirm B+L products, stock and authorisation."
                        )
                    else:
                        st.info("Google Places returned no matching businesses. Open the Maps search above to broaden the results.")
                except Exception as exc:
                    st.warning(
                        "Could not load in-page Google Places listings. The Google Maps search link above still works. "
                        f"Details: {str(exc)[:180]}"
                    )
            else:
                st.caption(
                    "For a no-API-key setup, the live Google Maps link opens the store listings. "
                    "To display business names inside this page, add a Google Places API key; Google Maps Platform "
                    "may require billing and usage charges."
                )

# ---------- Chat ----------
elif st.session_state.page == "Chat":
    st.markdown('<h2 class="section">Ask SmartGuide</h2><p class="sub">Ask about product information, lens basics and lens care. Answers are generated by a free-tier AI model using your Excel database.</p>', unsafe_allow_html=True)
    quick_col, chat_col = st.columns([.78, 2.2], gap="medium")
    with quick_col:
        st.markdown('<div class="quickbox"><h3>Try asking</h3></div>', unsafe_allow_html=True)
        quicks = [
            "Tell me about Biotrue solution",
            "What is renu fresh used for?",
            "Do you have lenses for astigmatism?",
            "I am new to contact lenses. Where do I start?",
            "Show me coloured lenses",
            "Where can I buy Bausch + Lomb products?",
        ]
        for i, q in enumerate(quicks):
            if st.button(q, key=f"quick_{i}", use_container_width=True):
                ask_smartguide(q); st.rerun()
        if st.button("Upload prescription image", use_container_width=True):
            st.session_state.page = "Prescription"; st.rerun()

    with chat_col:
        st.markdown("""<div class="chatbox"><div class="chathead"><span class="dot"></span>
        <div><b>SmartGuide assistant</b><small>OpenRouter AI · B+L workbook grounded</small></div></div></div>""", unsafe_allow_html=True)
        st.markdown('<div class="chatmessages">', unsafe_allow_html=True)
        for item in st.session_state.chat_history:
            role = item["role"]
            css = "user" if role == "user" else "bot"
            content = html.escape(item["text"])
            st.markdown(f'<div class="msg {css}">{content}</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
        # Show product cards from the latest assistant turn.
        for item in reversed(st.session_state.chat_history):
            if item["role"] == "bot":
                show_product_cards(item.get("products", []), item.get("show_products", False))
                break
        with st.form("chat_form", clear_on_submit=True):
            qcol, sendcol = st.columns([5, 1])
            with qcol:
                user_question = st.text_input("Question", label_visibility="collapsed", placeholder="Ask about a product, lens type or lens care…")
            with sendcol:
                send = st.form_submit_button("Send ↗", type="primary", use_container_width=True)
        if send and user_question:
            ask_smartguide(user_question)
            st.rerun()
        if st.button("Clear conversation", key="clear_chat"):
            st.session_state.chat_history = [{
                "role": "bot",
                "text": "Hi! I can help you explore B+L products and lens-care information. What would you like to know?",
                "products": [], "show_products": False
            }]
            st.rerun()
        st.markdown('<p class="smallnote">Concept prototype. Product suitability, prescription and lens fit must be confirmed by an eye-care professional.</p>', unsafe_allow_html=True)

    if st.session_state.get("suggested_question"):
        suggested = st.session_state.pop("suggested_question")
        ask_smartguide(suggested)
        st.rerun()

# ---------- Prescription companion ----------
elif st.session_state.page == "Prescription":
    st.markdown('<h2 class="section">Prescription companion</h2><p class="sub">Upload a JPG or PNG image for a short AI-generated explanation of clearly visible prescription terms.</p>', unsafe_allow_html=True)
    rx_col, info_col = st.columns([1, .82], gap="medium")
    with rx_col:
        st.markdown('<div class="rxbox"><h3>Upload prescription image</h3><p>Choose a clear JPG, JPEG or PNG photo. AI can explain visible abbreviations, but it cannot select contact lenses or prescribe a product.</p></div>', unsafe_allow_html=True)
        rx_file = st.file_uploader("Choose prescription image", type=["jpg", "jpeg", "png"], key="rx_image")
        if rx_file:
            st.image(rx_file, caption="Uploaded image preview", use_container_width=True)
            if st.button("Generate AI guide", type="primary", use_container_width=True):
                if not ai_client:
                    st.error("AI is not connected. Add OPENROUTER_API_KEY to Streamlit Secrets.")
                else:
                    mime = "image/png" if rx_file.type == "image/png" else "image/jpeg"
                    encoded_image = base64.b64encode(rx_file.getvalue()).decode("utf-8")
                    image_data_url = f"data:{mime};base64,{encoded_image}"
                    prompt = """
You are an educational prescription terminology guide, not an optometrist.
Inspect the uploaded image only for text that is clearly legible.
Never guess unclear digits, signs, decimals or abbreviations. If something is unclear, say unreadable.
Keep the answer under 130 words with these headings:
1. What I can read
2. What the terms generally mean
3. Ask your eye-care professional
Explain SPH, CYL, AXIS and ADD only if visible and legible.
Do not diagnose a condition, recommend or select a Bausch + Lomb product,
choose contact lens power, convert spectacle power to contact lens power,
determine fit, or tell the user what to purchase.
Clearly say that all values must be confirmed against the original prescription
by an optometrist/ophthalmologist before any lens decision.
If the image is not a prescription or is unreadable, say so.
"""
                    try:
                        with st.spinner("AI is reading the visible text…"):
                            result = ai_client.chat.completions.create(
                                model=OPENROUTER_MODEL,
                                messages=[{
                                    "role": "user",
                                    "content": [
                                        {"type": "text", "text": prompt},
                                        {"type": "image_url", "image_url": {"url": image_data_url}},
                                    ],
                                }],
                                temperature=0.1,
                                max_tokens=350,
                            )
                        st.session_state.rx_guide = (result.choices[0].message.content or "").strip()
                    except Exception as exc:
                        st.error(f"Could not generate the guide: {str(exc)[:300]}")
        if st.session_state.rx_guide:
            st.markdown("### Your AI-generated guide")
            st.info(st.session_state.rx_guide)
            st.markdown('<div class="warning"><b>Important:</b> This is an educational explanation, not a prescription reading service or medical advice. Do not order lenses or change a prescription based on this output. Confirm every value with your eye-care professional.</div>', unsafe_allow_html=True)
    with info_col:
        st.markdown("""<div class="rxbox"><h3>What this guide can do</h3>
        <p>1. Accept JPG, JPEG and PNG images<br>
        2. Explain clearly visible prescription terms<br>
        3. Flag unreadable or uncertain values<br>
        4. Prepare questions for your optometrist</p>
        <h3 style="margin-top:22px">What it cannot do</h3>
        <p>Choose contact-lens power, convert spectacle power, determine fit, diagnose an eye condition or prescribe treatment.</p>
        <div class="warning"><b>Demo safety:</b> Use a fictional/sample prescription for demonstrations. Do not upload real customer prescriptions or identifiable health information to a free-tier AI service.</div>
        </div>""", unsafe_allow_html=True)

# ---------- Footer ----------
st.markdown("---")
st.markdown(
    '<p class="smallnote">B+L SmartGuide · Concept prototype for India · Product information is grounded in the supplied workbook. '
    'The workbook identifies itself as prototype data, not an official Bausch + Lomb API. '
    'Check official product information for current details. This prototype does not verify retailer authorisation.</p>',
    unsafe_allow_html=True
)
