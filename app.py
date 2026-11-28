"""SaafHawa — Urban Air Quality Assistant (PromptWars Virtual, Challenge 06).

Run:  pip install -r requirements.txt
      streamlit run app.py

Live data: current PM2.5 / US AQI + hourly forecast from the Open-Meteo
Air Quality API (free, no key).  Everything else (air band, routine,
purifier CADR, CO2 saved) is computed in this file with simple formulas.
Gen AI: "Ask SaafHawa" sends the question plus the live reading, the 48h
forecast summary and the household profile to Google Gemini (REST API,
key from Streamlit secrets GEMINI_API_KEY).  If no key is set or the call
fails, it falls back to the rule-based answer.
"""
import json
import os

import streamlit as st
import streamlit.components.v1 as components

from saafhawa_core import (
    CITIES, MAX_QUESTION_CHARS, aqi_band, ask_gemini, build_prompt, build_routine, clean_question,
    commute_co2_saved_km, forecast_summary, next_48h, purifier_cadr, rule_answer, safe_answer_html,
)
from saafhawa_core import fetch_aqi as _fetch_aqi


@st.cache_data(ttl=600, show_spinner=False)
def fetch_aqi(lat, lon):
    """Open-Meteo air-quality API: current + hourly PM2.5, no key needed (cached 10 min)."""
    return _fetch_aqi(lat, lon)


def gemini_key():
    try:
        k = st.secrets.get("GEMINI_API_KEY")
    except Exception:  # noqa: BLE001 - no secrets file locally
        k = None
    return k or os.environ.get("GEMINI_API_KEY")


def embed(html, height):
    """Animated HTML/JS block in an iframe (st.iframe on new Streamlit, components.html on older)."""
    if hasattr(st, "iframe"):
        st.iframe(html, height=height)
    else:
        components.html(html, height=height)


def md(html):
    """Render raw HTML via markdown (strip indentation so it isn't a code block)."""
    st.markdown("\n".join(line.strip() for line in html.splitlines() if line.strip()), unsafe_allow_html=True)


# ---------------------------------------------------------------- page + theme
st.set_page_config(page_title="SaafHawa — Urban Air Quality Assistant", page_icon="🌸", layout="centered")

md("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;800&display=swap');
html, body, .stMarkdown, p, label { font-family: 'Poppins', sans-serif; }
.stApp {
  background: linear-gradient(-45deg, #FFE5EC, #E2ECFF, #E3F9F1, #FFF1DC, #EFE3FF);
  background-size: 400% 400%;
  animation: bgshift 18s ease infinite;
}
@keyframes bgshift { 0%{background-position:0% 50%} 50%{background-position:100% 50%} 100%{background-position:0% 50%} }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stSidebar"] { background: rgba(255,255,255,0.55); backdrop-filter: blur(14px); }
.block-container { padding-top: 2rem; max-width: 820px; }
.blob { position: fixed; border-radius: 50%; filter: blur(48px); opacity: .55; z-index: 0; pointer-events: none; }
.b1 { width: 320px; height: 320px; background: #FFC8DD; top: -80px; left: -90px; animation: float1 14s ease-in-out infinite; }
.b2 { width: 280px; height: 280px; background: #A2D2FF; bottom: -60px; right: -70px; animation: float2 16s ease-in-out infinite; }
.b3 { width: 220px; height: 220px; background: #CDF5D8; top: 40%; right: 20%; animation: float1 20s ease-in-out infinite reverse; }
@keyframes float1 { 0%,100%{transform:translate(0,0) scale(1)} 50%{transform:translate(60px,40px) scale(1.15)} }
@keyframes float2 { 0%,100%{transform:translate(0,0) scale(1)} 50%{transform:translate(-50px,-60px) scale(1.1)} }
.dot { position: fixed; bottom: -20px; width: 10px; height: 10px; border-radius: 50%; z-index: 0; pointer-events: none;
       background: rgba(255,255,255,.85); box-shadow: 0 0 12px rgba(255,255,255,.9); animation: rise linear infinite; }
@keyframes rise { 0%{transform:translateY(0) translateX(0); opacity:0} 10%{opacity:.9} 100%{transform:translateY(-110vh) translateX(80px); opacity:0} }
.hero { text-align:center; margin: .5rem 0 1.2rem; position: relative; z-index: 1; animation: fadeUp .9s ease both; }
.hero h1 { font-size: 3rem; font-weight: 800; margin: 0; padding: 0;
  background: linear-gradient(90deg,#FF8FAB,#9D8DF1,#5EC8D8,#7ED957,#FF8FAB); background-size: 300% auto;
  -webkit-background-clip: text; background-clip: text; color: transparent; animation: shimmer 6s linear infinite; }
.hero p { color:#4A5270; margin:.3rem 0 0; font-size:1.02rem; }
.wind { display:inline-block; animation: sway 3s ease-in-out infinite; -webkit-text-fill-color: initial; }
@keyframes shimmer { to { background-position: 300% center; } }
@keyframes sway { 0%,100%{transform:rotate(-8deg)} 50%{transform:rotate(8deg) translateX(4px)} }
@keyframes fadeUp { from{opacity:0; transform:translateY(24px)} to{opacity:1; transform:none} }
.card { background: rgba(255,255,255,.62); backdrop-filter: blur(12px); border: 1px solid rgba(255,255,255,.8);
        border-radius: 22px; padding: 1.1rem 1.3rem; margin: .8rem 0; box-shadow: 0 10px 30px rgba(140,120,200,.15);
        position: relative; z-index: 1; animation: fadeUp .8s ease both; transition: transform .25s ease, box-shadow .25s ease; color:#3D4466; }
.card:hover { transform: translateY(-4px); box-shadow: 0 16px 36px rgba(140,120,200,.25); }
.card h3 { margin: 0 0 .6rem; padding: 0; color:#3D4466; font-size:1.15rem; }
.tip { display:flex; gap:.8rem; align-items:flex-start; padding:.7rem .9rem; margin:.5rem 0; border-radius:16px;
       background: rgba(255,255,255,.7); animation: slideIn .7s ease both; color:#3D4466; }
.tip .ic { font-size:1.5rem; animation: bob 2.4s ease-in-out infinite; display:inline-block; }
@keyframes slideIn { from{opacity:0; transform:translateX(-30px)} to{opacity:1; transform:none} }
@keyframes bob { 0%,100%{transform:translateY(0)} 50%{transform:translateY(-6px)} }
.stats { display:grid; grid-template-columns: 1fr 1fr; gap:.8rem; }
.stat { border-radius:20px; padding:1rem; text-align:center; animation: pop .7s cubic-bezier(.2,1.4,.4,1) both; }
.stat .big { font-size:2rem; font-weight:800; color:#3D4466; }
.stat .lbl { font-size:.85rem; color:#4A5270; }
@keyframes pop { from{opacity:0; transform:scale(.7)} to{opacity:1; transform:scale(1)} }
.foot { text-align:center; color:#4A5270; font-size:.8rem; margin-top:1.5rem; position:relative; z-index:1; }
.stButton>button { border-radius: 999px; border: none; color:#3D4466; font-weight:600;
  background: linear-gradient(90deg,#FFC8DD,#BDE0FE,#CDF5D8); background-size:200% auto; transition: .4s; }
.stButton>button:hover { background-position: right center; transform: scale(1.04); color:#3D4466; }
.stButton>button:focus-visible, input:focus-visible, [role="slider"]:focus-visible, [role="checkbox"]:focus-visible {
  outline: 3px solid #3D4466 !important; outline-offset: 2px; }
.sr-only { position:absolute; width:1px; height:1px; padding:0; margin:-1px; overflow:hidden; clip:rect(0,0,0,0); white-space:nowrap; border:0; }
@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation: none !important; transition: none !important; }
  .dot, .blob { display:none; } }
@media (max-width: 600px) { .hero h1 { font-size: 2.2rem; } .stats { grid-template-columns: 1fr; } }
</style>
<div aria-hidden="true"><div class="blob b1"></div><div class="blob b2"></div><div class="blob b3"></div>
<div class="dot" style="left:8%;animation-duration:14s;animation-delay:0s"></div>
<div class="dot" style="left:22%;width:6px;height:6px;animation-duration:11s;animation-delay:3s"></div>
<div class="dot" style="left:41%;animation-duration:17s;animation-delay:6s"></div>
<div class="dot" style="left:63%;width:7px;height:7px;animation-duration:12s;animation-delay:1s"></div>
<div class="dot" style="left:80%;animation-duration:15s;animation-delay:4s"></div>
<div class="dot" style="left:92%;width:5px;height:5px;animation-duration:10s;animation-delay:7s"></div>
</div>
<header class="hero" role="banner">
<h1 aria-label="SaafHawa"><span class="wind" aria-hidden="true">🌬️</span> SaafHawa</h1>
<p>Your family's winter-smog buddy · live air, a low-emission routine and indoor air hacks</p>
</header>
""")

city = st.selectbox("📍 Your city", list(CITIES), index=0)
lat, lon = CITIES[city]

with st.sidebar:
    st.markdown("### 🏡 Your household")
    kids = st.checkbox("👶 Children at home")
    elderly = st.checkbox("👵 Elderly at home")
    asthma = st.checkbox("🫁 Asthma / heart condition in family")
    commute_km = st.slider("🚗 Daily car commute (km)", 0, 60, 10)
    bedroom_sqft = st.slider("🛏️ Bedroom size (sq ft)", 80, 400, 120)
    incense = st.checkbox("🕯️ Burn incense / mosquito coils")

# ---------------------------------------------------------------- live air
pm25 = us_aqi = None
pts = []
cur = {}
try:
    data = fetch_aqi(lat, lon)
    cur = data.get("current") or {}
    pm25, us_aqi = cur.get("pm2_5"), cur.get("us_aqi")
    pts = next_48h(data)
    fetch_error = None
except Exception as exc:  # noqa: BLE001 - keep the app usable
    fetch_error = str(exc)

label, advice, soft, deep, emo = aqi_band(pm25)

if fetch_error:
    st.warning(f"Live AQI unavailable right now ({fetch_error}). The plan below still works.")
else:
    pct = min((pm25 or 0) / 250.0, 1.0)
    when = (cur.get("time") or "").replace("T", " ")
    gauge = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;800&display=swap');
body{{margin:0;background:transparent;font-family:Poppins,sans-serif}}
@media (prefers-reduced-motion: reduce){{*{{animation:none!important;transition:none!important}}}}
@keyframes in{{from{{opacity:0;transform:translateY(20px) scale(.97)}}to{{opacity:1;transform:none}}}}
@keyframes pulse{{0%,100%{{transform:scale(1)}}50%{{transform:scale(1.12)}}}}
@keyframes spin{{to{{transform:rotate(360deg)}}}}
.ring{{transition:stroke-dashoffset 2s cubic-bezier(.2,.8,.2,1)}}
.emo{{font-size:44px;animation:pulse 2.2s ease-in-out infinite;display:inline-block}}
.orbit{{transform-origin:90px 90px;animation:spin 8s linear infinite}}
</style>
<div style="background:linear-gradient(135deg,{soft},#ffffffcc);border-radius:26px;padding:22px;display:flex;
 align-items:center;gap:22px;flex-wrap:wrap;justify-content:center;box-shadow:0 12px 30px rgba(140,120,200,.18);
 animation:in .9s ease both;margin:6px">
 <svg width="180" height="180" viewBox="0 0 180 180" role="img" aria-label="PM2.5 {pm25} micrograms per cubic metre, {label}, US AQI {us_aqi}">
  <circle cx="90" cy="90" r="74" fill="none" stroke="#ffffffaa" stroke-width="16"/>
  <circle class="ring" id="ring" cx="90" cy="90" r="74" fill="none" stroke="{deep}" stroke-width="16"
   stroke-linecap="round" stroke-dasharray="465" stroke-dashoffset="465" transform="rotate(-90 90 90)"/>
  <g class="orbit"><circle cx="90" cy="8" r="5" fill="{deep}" opacity=".6"/></g>
  <text x="90" y="88" text-anchor="middle" font-size="40" font-weight="800" fill="#3D4466" id="num">0</text>
  <text x="90" y="112" text-anchor="middle" font-size="13" fill="#4A5270">PM2.5 µg/m³</text>
 </svg>
 <div style="min-width:220px;max-width:360px">
  <div style="font-size:14px;color:#4A5270">Air right now in <b>{city}</b></div>
  <div style="display:flex;align-items:center;gap:10px"><span class="emo" aria-hidden="true">{emo}</span>
   <span style="font-size:34px;font-weight:800;color:{deep}">{label}</span></div>
  <div style="color:#3D4466;font-size:15px;margin:4px 0 10px">{advice}</div>
  <span style="background:#ffffffcc;border-radius:999px;padding:6px 14px;font-size:13px;color:#3D4466">US AQI <b id="aqi">0</b></span>
  <div style="font-size:11px;color:#4A5270;margin-top:8px">Live from Open-Meteo · {when} local time</div>
 </div>
</div>
<script>
const target={pm25 if pm25 is not None else 0}, aqi={us_aqi if us_aqi is not None else 0};
setTimeout(()=>document.getElementById('ring').style.strokeDashoffset={465 * (1 - pct):.1f},150);
let t0=null;function step(ts){{if(!t0)t0=ts;const p=Math.min((ts-t0)/1800,1),e=1-Math.pow(1-p,3);
document.getElementById('num').textContent=(target*e).toFixed(1);
document.getElementById('aqi').textContent=Math.round(aqi*e);if(p<1)requestAnimationFrame(step);}}
requestAnimationFrame(step);
</script>"""
    embed(gauge, 260)
    st.markdown(f'<p class="sr-only">Air right now in {city}: PM2.5 {pm25} µg/m³, {label}. {advice} US AQI {us_aqi}.</p>',
                unsafe_allow_html=True)

    if pts:
        labels = [t[11:16] for t, _ in pts]
        days = [t[8:10] + "/" + t[5:7] for t, _ in pts]
        vals = [v for _, v in pts]
        chart = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;800&display=swap');
body{{margin:0;background:transparent;font-family:Poppins,sans-serif}}
@media (prefers-reduced-motion: reduce){{*{{animation:none!important;transition:none!important}}}}
#line{{stroke-dasharray:3000;stroke-dashoffset:3000;animation:draw 2.4s ease forwards}}
#area{{opacity:0;animation:fade 1.2s 1.2s ease forwards}}
@keyframes draw{{to{{stroke-dashoffset:0}}}} @keyframes fade{{to{{opacity:1}}}}
@keyframes in{{from{{opacity:0;transform:translateY(20px)}}to{{opacity:1;transform:none}}}}
#tip{{position:absolute;pointer-events:none;background:#3D4466;color:#fff;font-size:12px;padding:5px 9px;border-radius:10px;
 opacity:0;transition:opacity .15s;white-space:nowrap}}
</style>
<div style="background:rgba(255,255,255,.7);border-radius:26px;padding:16px 18px 8px;margin:6px;
 box-shadow:0 12px 30px rgba(140,120,200,.15);position:relative;animation:in .9s .2s ease both">
<div style="color:#3D4466;font-weight:600;font-size:16px">📈 PM2.5 forecast · next 48 hours</div>
<div style="color:#4A5270;font-size:12px">Tap or hover the line · dashed lines = Good (30) and Poor (90) limits</div>
<svg id="c" role="img" aria-label="{forecast_summary(pts)}" viewBox="0 0 760 230" style="width:100%;height:auto;margin-top:6px">
 <defs>
  <linearGradient id="lg" x1="0" x2="1"><stop offset="0" stop-color="#9D8DF1"/><stop offset=".5" stop-color="#FF8FAB"/><stop offset="1" stop-color="#5EC8D8"/></linearGradient>
  <linearGradient id="ag" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#FFC8DD" stop-opacity=".8"/><stop offset="1" stop-color="#BDE0FE" stop-opacity=".1"/></linearGradient>
 </defs>
 <g id="grid"></g><path id="area" fill="url(#ag)"/>
 <path id="line" fill="none" stroke="url(#lg)" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
 <circle id="dot" r="7" fill="#fff" stroke="#FF8FAB" stroke-width="3" opacity="0"/>
</svg>
<div id="tip"></div>
</div>
<script>
const V={json.dumps(vals)}, L={json.dumps(labels)}, D={json.dumps(days)};
const W=760,H=230,P={{l:36,r:10,t:10,b:28}};
const mx=Math.max(100,...V)*1.1, n=V.length;
const X=i=>P.l+i*(W-P.l-P.r)/Math.max(n-1,1), Y=v=>H-P.b-v*(H-P.t-P.b)/mx;
let d='';V.forEach((v,i)=>{{if(i==0){{d+=`M${{X(i)}},${{Y(v)}}`;return;}}const x0=X(i-1),y0=Y(V[i-1]),x1=X(i),y1=Y(v),cx=(x0+x1)/2;d+=` C${{cx}},${{y0}} ${{cx}},${{y1}} ${{x1}},${{y1}}`;}});
document.getElementById('line').setAttribute('d',d);
document.getElementById('area').setAttribute('d',d+` L${{X(n-1)}},${{H-P.b}} L${{X(0)}},${{H-P.b}} Z`);
const g=document.getElementById('grid');let s='';
[30,90].forEach(v=>{{if(v<mx)s+=`<line x1="${{P.l}}" x2="${{W-P.r}}" y1="${{Y(v)}}" y2="${{Y(v)}}" stroke="${{v==30?'#2E9E6A':'#D9692B'}}" stroke-dasharray="6 6" opacity=".5"/><text x="4" y="${{Y(v)+4}}" font-size="11" fill="#4A5270">${{v}}</text>`}});
for(let i=0;i<n;i+=6)s+=`<text x="${{X(i)}}" y="${{H-8}}" font-size="11" fill="#4A5270" text-anchor="middle">${{L[i]}}</text>`;
g.innerHTML=s;
const svg=document.getElementById('c'),dot=document.getElementById('dot'),tip=document.getElementById('tip');
function mv(e){{const r=svg.getBoundingClientRect(),cx=(e.touches?e.touches[0].clientX:e.clientX)-r.left;
let i=Math.round(((cx/r.width*W)-P.l)/((W-P.l-P.r)/Math.max(n-1,1)));i=Math.max(0,Math.min(n-1,i));
dot.setAttribute('cx',X(i));dot.setAttribute('cy',Y(V[i]));dot.setAttribute('opacity',1);
tip.textContent=`${{D[i]}} ${{L[i]}} · ${{V[i]}} µg/m³`;tip.style.opacity=1;
tip.style.left=Math.min(X(i)/W*r.width+10,r.width-150)+'px';tip.style.top=(Y(V[i])/H*r.height+40)+'px';}}
svg.addEventListener('mousemove',mv);svg.addEventListener('touchmove',mv,{{passive:true}});svg.addEventListener('touchstart',mv,{{passive:true}});
svg.addEventListener('mouseleave',()=>{{dot.setAttribute('opacity',0);tip.style.opacity=0;}});
</script>"""
        embed(chart, 340)
        st.caption(forecast_summary(pts))
        with st.expander("View the 48-hour forecast as a table"):
            st.table([{"Date": d, "Time": t, "PM2.5 (µg/m³)": v} for d, t, v in zip(days, labels, vals)])

# ---------------------------------------------------------------- routine
tips = build_routine(commute_km, kids=kids, elderly=elderly, asthma=asthma, incense=incense)

rows = "".join(
    f'<li class="tip" style="animation-delay:{0.15 * i:.2f}s"><span class="ic" aria-hidden="true" style="animation-delay:{0.3 * i:.1f}s">{ic}</span><span>{txt}</span></li>'
    for i, (ic, txt) in enumerate(tips)
)
md(f'<div class="card" style="animation-delay:.2s"><h3><span aria-hidden="true">✨ </span>Your low-emission routine</h3><ul style="list-style:none;padding:0;margin:0">{rows}</ul></div>')

# ---------------------------------------------------------------- numbers
cadr = purifier_cadr(bedroom_sqft)
co2 = commute_co2_saved_km(commute_km)
md(f"""
<div class="card" style="animation-delay:.35s">
<h3><span aria-hidden="true">🧮 </span>Worked out for your home</h3>
<div class="stats">
<div class="stat" style="background:linear-gradient(135deg,#E2ECFF,#F3E8FF);animation-delay:.5s">
<div class="big">{cadr} m³/h</div><div class="lbl">Purifier CADR for your {bedroom_sqft} sq ft bedroom (4 air changes/hour). Buy by CADR, not brand claims.</div></div>
<div class="stat" style="background:linear-gradient(135deg,#E3F9F1,#FFF6D9);animation-delay:.65s">
<div class="big">{co2} kg</div><div class="lbl">CO₂ saved per week by taking metro/bus for {commute_km} km/day (0.12 kg/km).</div></div>
</div>
</div>
""")

# ---------------------------------------------------------------- ask
GKEY = gemini_key()
sub = ("Powered by Google Gemini, grounded in the live reading, forecast and your household."
       if GKEY else "Answers come from the live reading above and simple rules.")
md('<div class="card" style="animation-delay:.5s"><h3><span aria-hidden="true">💬 </span>Ask SaafHawa</h3>'
   f'<div style="color:#4A5270;font-size:.9rem">{sub}</div></div>')
q = st.text_input("Your question about the air (English, Hindi or Hinglish)", max_chars=MAX_QUESTION_CHARS,
                  placeholder="e.g. Is it safe for my 8-year-old to play outside this evening?")
if st.button("✨ Get my plan", help="Get an answer based on the live reading, forecast and your household"):
    q = clean_question(q)
    if not q:
        st.info("Type a question first, for example: Can my kids play outside this evening?")
    else:
        answer_html = rule_answer(pm25, pts, sensitive=(kids or elderly or asthma))
        tag = "Rule-based answer"
        if GKEY:
            prompt = build_prompt(city, pm25, us_aqi, pts, q, kids=kids, elderly=elderly, asthma=asthma,
                                  incense=incense, commute_km=commute_km, bedroom_sqft=bedroom_sqft)
            try:
                with st.spinner("Asking Gemini…"):
                    text, model = ask_gemini(prompt, GKEY)
                answer_html = safe_answer_html(text)
                tag = f"✨ Answered by Google Gemini ({model})"
            except Exception:  # noqa: BLE001 - fall back to rules
                tag = "Gemini didn't respond, showing the rule-based answer"
        md(f'<div class="card" role="status" aria-live="polite" style="background:{soft}cc">{answer_html}'
           f'<div style="margin-top:.5rem;font-size:.75rem;color:#4A5270">{tag}</div></div>')

md('<div class="foot">Live data: Open-Meteo Air Quality API · Routine, CADR and CO₂ are computed in code · '
   f'{"Gen AI: Google Gemini" if GKEY else "Gemini key not set"} · Made with 💗 in Nashik</div>')
