"""Render the profile cards; --refresh retrieves the public GitHub calendar."""
import argparse, calendar, json, os, re
from collections import defaultdict
from datetime import date, timedelta
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data"
USER="Saswat545"
STATIC=os.environ.get("STATIC")=="1"
INK="#151916"; PAPER="#f4f4ef"; MUTED="#626b60"; LINE="#d8ddd4"
GREEN="#28552b"; LIME="#b4dc6b"; DARK="#111813"
FONTS=json.loads((DATA/"fonts.json").read_text())
COLORS=["#e1e6dc","#d0e7ad","#a8cf76","#61944d","#28552b"]

class CalendarParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.cells=[]; self.tips={}; self.tip=None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if a.get("data-date") and tag in ("td","rect"):
            self.cells.append(a)
        if tag=="tool-tip":
            self.tip=(a.get("id"),a.get("for"),[])
    def handle_data(self,txt):
        if self.tip: self.tip[2].append(txt)
    def handle_endtag(self,tag):
        if tag=="tool-tip" and self.tip:
            i,f,p=self.tip
            for key in (i,f):
                if key: self.tips[key]="".join(p)
            self.tip=None

def validate(days, fresh=False):
    dates=[date.fromisoformat(x["date"]) for x in days]
    if not 350<=len(days)<=380 or len(set(dates))!=len(days):
        raise ValueError("Unexpected calendar size")
    if any(b-a!=timedelta(days=1) for a,b in zip(dates,dates[1:])):
        raise ValueError("Calendar dates are not contiguous")
    if any(type(x["count"]) is not int or x["count"]<0 for x in days):
        raise ValueError("Invalid count")
    if fresh and not -1 <= (date.today()-dates[-1]).days <= 3:
        raise ValueError("Calendar not current")
    return days

def parse_calendar(html):
    p=CalendarParser();p.feed(html)
    found={}
    for a in p.cells:
        raw=a.get("data-count")
        if raw is None:
            label=(a.get("aria-label") or p.tips.get(a.get("aria-labelledby")) or p.tips.get(a.get("id")) or "")
            m=re.search(r"(\d[\d,]*)\s+contribution",label,re.I)
            if m: raw=m.group(1).replace(",","")
            elif re.search(r"no contributions",label,re.I): raw="0"
            else: raise ValueError("Missing contribution count for "+a["data-date"])
        d=a["data-date"]; n=int(raw)
        if d in found and found[d]!=n: raise ValueError("Conflicting dates")
        found[d]=n
    return validate([{"date":d,"count":n} for d,n in sorted(found.items())])

def refresh():
    req=Request("https://github.com/users/"+USER+"/contributions",
                headers={"User-Agent":"Saswat545-profile-calendar/1.0","Accept":"text/html"})
    with urlopen(req,timeout=30) as response:
        days=parse_calendar(response.read().decode("utf-8"))
    validate(days,True)
    return days

def text(x,y,value,size=20,fill=INK,weight=400,anchor="start",extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}" {extra}>{escape(str(value))}</text>'
def rect(x,y,w,h,fill,rx=0,extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" {extra}/>'
def anim(name,delay=0):
    return "" if STATIC else f'class="{name}" style="animation-delay:{delay:.3f}s"'
def group(inner,name,delay):
    return f'<g {anim(name,delay)}>{inner}</g>'
def card(w,h,title,body,mono=False):
    styles="@font-face{font-family:ProfileSans;src:url(data:font/woff;base64,"+FONTS["DejaVuSans"]+") format('woff')}"
    if mono: styles+="@font-face{font-family:ProfileMono;src:url(data:font/woff;base64,"+FONTS["DejaVuSansMono"]+") format('woff')}"
    styles+="text{font-family:ProfileSans,'Segoe UI',sans-serif}.mono{font-family:ProfileMono,monospace}"
    if not STATIC: styles+="""
    .rise{animation:rise .7s both}.fade{animation:fade .5s both}
    .bar{transform-box:fill-box;transform-origin:bottom;animation:bar .85s both}
    @keyframes rise{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:translateY(0)}}
    @keyframes fade{from{opacity:0}to{opacity:1}}
    @keyframes bar{from{transform:scaleY(.04);opacity:.3}to{transform:scaleY(1);opacity:1}}
    @media(prefers-reduced-motion:reduce){*{animation:none!important}}
    """
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img"><title>{escape(title)}</title><style>{styles}</style>{rect(1,1,w-2,h-2,PAPER,22,"stroke="+chr(34)+LINE+chr(34))}{body}</svg>\n'
def hero():
    b=rect(650,17,333,326,DARK,16)
    b+=text(675,45,"PORTRAIT / ASCII",12,LIME,700)
    for i,row in enumerate((DATA/"portrait.txt").read_text().splitlines()):
        b+=group(text(672,61+i*8.15,row,10.2,LIME,extra='class="mono" xml:space="preserve"'),"fade",.25+i*.035)
    b+=text(675,326,"SK / CHENNAI, INDIA",12,"#a8b3a5")
    b+=text(35,45,"S K   /   PERSONAL INDEX     01",14,GREEN,700)
    b+=group(text(30,121,"Saswat",70,INK,700),"rise",.05)
    b+=group(text(30,196,"Khandai.",70,GREEN,700),"rise",.18)
    b+=group(text(36,238,"AI / ML ENGINEERING  +  APPLIED RESEARCH",17,INK,700),"rise",.34)
    b+=text(36,271,"Building reliable, evidence-driven intelligent systems.",17,MUTED)
    b+=rect(36,294,550,1,LINE)
    b+=text(36,322,"B.Tech IT  /  SRMIST  /  Class of 2028",17,GREEN,700)
    return card(1000,360,"Saswat Khandai — AI / ML engineering and applied research",b,True)

def stats(days):
    dates=[date.fromisoformat(x["date"]) for x in days]
    vals=[x["count"] for x in days]; months=defaultdict(int)
    for d,n in zip(dates,vals): months[d.strftime("%Y-%m")]+=n
    streak=longest=0
    for n in vals:
        streak=streak+1 if n else 0; longest=max(longest,streak)
    current=0
    for n in reversed(vals[:-1] if vals[-1]==0 else vals):
        if not n: break
        current+=1
    return dates,vals,months,current,longest
def heatmap(days):
    ds,ns,_,_,_=stats(days)
    first=ds[0]-timedelta(days=(ds[0].weekday()+1)%7)
    b=text(35,39,"01 / CONTRIBUTION CALENDAR",14,GREEN,700)
    b+=text(35,79,f"{sum(ns):,} contributions",32,INK,700)
    b+=text(965,76,f"{ds[0]:%d %b %Y} - {ds[-1]:%d %b %Y}",15,MUTED,anchor="end")
    seen=set()
    for d,n in zip(ds,ns):
        w=(d-first).days//7; r=(d-first).days%7; x=74+w*16.1; y=117+r*14
        month=d.strftime("%Y-%m")
        if month not in seen:
            seen.add(month);b+=text(x,108,d.strftime("%b"),12,MUTED)
        level=0 if not n else 1 if n<=3 else 2 if n<=8 else 3 if n<=19 else 4
        b+=f'<g {anim("fade",.55+w*.018)}><title>{d}: {n} contributions</title>{rect(round(x,1),y,12,12,COLORS[level],2)}</g>'
    for i,l in [(1,"Mon"),(3,"Wed"),(5,"Fri")]: b+=text(35,127+i*14,l,12,MUTED)
    b+=text(35,240,"Public GitHub activity / refreshed by GitHub Actions",13,MUTED)
    b+=text(818,240,"Less",12,MUTED,anchor="end")
    for i,c in enumerate(COLORS): b+=rect(825+i*17,228,13,13,c,2)
    b+=text(945,240,"More",12,MUTED)
    return card(1000,260,"GitHub contributions heatmap",b)

def activity(days):
    ds,ns,months,current,longest=stats(days); top=max(months,key=months.get); peak=max(ns)
    b=text(35,39,"02 / ACTIVITY IN NUMBERS",14,GREEN,700)
    b+=text(35,77,"Monthly contribution rhythm",28,INK,700)
    b+=text(964,76,"Peak month: "+date.fromisoformat(top+"-01").strftime("%b %Y"),15,GREEN,700,anchor="end")
    tw=930/len(months)
    b+=rect(35,220,930,1,LINE)
    for i,(m,n) in enumerate(months.items()):
        x=35+i*tw+tw*.15; w=tw*.70; h=round(n/max(months.values())*106,1)
        if h: b+=group(rect(round(x,1),220-h,round(w,1),h,GREEN if m==top else "#a8cf76",4),"bar",1+i*.045)
        b+=group(text(round(x+w/2,1),212-h,n,13,GREEN if m==top else MUTED,700,anchor="middle"),"fade",1.4+i*.045)
        b+=text(round(x+w/2,1),245,date.fromisoformat(m+"-01").strftime("%b"),13,MUTED,anchor="middle")
    for j,(label,value) in enumerate([("ACTIVE DAYS",sum(n>0 for n in ns)),("CURRENT STREAK",f"{current}d"),("LONGEST STREAK",f"{longest}d"),("BUSIEST DAY",f"{peak} events")]):
        x=35+j*235
        b+=rect(x,268,215,1,LINE)
        b+=text(x,294,label,12,MUTED,700)
        b+=text(x,327,value,26,GREEN,700)
    return card(1000,350,"Monthly contribution chart with active days and streaks",b)

def tile(num,title,metric,desc,link,accent,bg):
    b=rect(1,1,318,208,bg,20)
    b+=text(20,32,num+" / FOCUS",12,accent,700)
    b+=text(20,64,title,22,INK,700)
    b+=group(text(20,112,metric,40,accent,700),"rise",1.5)
    b+=text(20,141,desc,14,MUTED)
    b+=rect(20,160,280,1,LINE)
    b+=text(20,187,link,14,accent,700)
    b+=text(297,187,"→",19,accent,700,anchor="end")
    return card(320,210,title,b)

PROJECTS=[
("sentinelx","SentinelX","SMART CONTRACT SECURITY","53 risk signals / 96.15% eval accuracy","XGBoost · SHAP · FastAPI"),
("resolveai","ResolveAI","EVIDENCE-AWARE RETRIEVAL","Recall@5: 66.8% → 71.7%","FAISS · BM25 · XGBoost"),
("aerotwin","AeroTwin","STRUCTURAL HEALTH MONITORING","20.6 mm mean localization error","SciPy · MLflow · Python"),
("travelpilot","TravelPilot","AGENTIC TRAVEL PLANNING","Schedule-aware itinerary repair","Gemini · FastAPI · React"),
("thermal","Thermal Noise Analyzer","QUANTUM / RF SIMULATION","QtHack04 · 2nd prize","Qiskit · PennyLane · Chart.js"),
("airquality","Air Quality ML","ENVIRONMENTAL DATA SCIENCE","8 Indian cities / Delhi R² 0.87","Python · SQL · Random Forest"),
]
def project(i,p):
    slug,name,tag,metric,stack=p
    b=rect(21,22,6,132,LIME,3)+text(42,35,f"0{i+1} / {tag}",12,GREEN,700)
    b+=group(text(41,76,name,28,INK,700),"rise",1.7+i*.075)
    b+=text(42,106,metric,15,MUTED)
    b+=rect(42,124,420,1,LINE)
    b+=text(42,150,stack,14,GREEN,700)
    b+=text(462,151,"→",19,GREEN,700,anchor="end")
    return card(490,174,name,b)

def render(days,out):
    out.mkdir(parents=True,exist_ok=True)
    cards={"hero":hero(),"heatmap":heatmap(days),"activity":activity(days),
        "systems":tile("01","AI systems","53","Engineered risk features","Explore SentinelX",GREEN,"#e9f0d9"),
        "research":tile("02","Research","285","Ultrasonic acquisitions","Explore AeroTwin","#375a57","#e3efea"),
        "engineering":tile("03","Engineering","7","Schedule-repair tests","Explore TravelPilot","#7a5735","#f2eadb")}
    cards.update({p[0]:project(i,p) for i,p in enumerate(PROJECTS)})
    for name,svg in cards.items():
        ElementTree.fromstring(svg)
        (out/(name+".svg")).write_text(svg,encoding="utf-8")
    print(f"Rendered {len(cards)} SVGs from {len(days)} days / {sum(x['count'] for x in days)} contributions")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh",action="store_true")
    parser.add_argument("--output",type=Path,default=ROOT/"cards")
    a=parser.parse_args()
    days=refresh() if a.refresh else validate(json.loads((DATA/"contributions.json").read_text())["days"])
    render(days,a.output)
    if a.refresh:
        (DATA/"contributions.json").write_text(json.dumps({"username":USER,"days":days},indent=2)+"\n",encoding="utf-8")
if __name__=="__main__":main()
