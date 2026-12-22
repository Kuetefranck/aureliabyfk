# Weekly refresh of data/offices.json: python3 -I tools/offices.py data/offices.json
import re,html,json,subprocess,statistics as st,sys,collections as C
from concurrent.futures import ThreadPoolExecutor as P
from datetime import date,timedelta
F=sys.argv[1]; END=date.today(); START=str(END-timedelta(days=134))
def page(n,slug=None):
    for _ in range(3):
        t=subprocess.run(['curl','-sS','-m','30','-A','Mozilla/5.0',f'https://famproperties.com/transactions/sale'+(f'/{slug}?page={n}' if slug else f'?type=commercial&page={n}')],capture_output=True,text=True).stdout
        out=[]
        for r in re.findall(r'(?s)<tr class="transition.*?</tr>',t):
            x=html.unescape(re.sub(r'\s+',' ',re.sub(r'<[^>]+>','',r)))
            b=re.search(r'text-ink">([^<]*)<span class="font-normal',r); d=re.search(r'dateTime="([^"]+)"',r)
            s=re.search(r'([\d,.]+) sqft',x); v=re.search(r'(?s)sr-only">AED </span>.*?</span>.*?</span>([\d,]+)',r)
            if b and d and s and v: out.append((html.unescape(b[1]).strip(),d[1],float(s[1].replace(',','')),float(v[1].replace(',','')),'Off-plan' in x and 'Developer' in x))
        if out: return out
    if slug and n>1: return []
    sys.exit(f'page {n} could not be read: change nothing')
# The long list repeats some sales on several pages and skips others, so each sale counts as often as it appears on one page,
# and the buildings that have their own page are read from there as well.
OWN='lumena-alta-by-omniyat lumena-by-omniyat berkeley-tower piazza-roma-tower-a piazza-roma-tower-b shahrukhz-by-danube burj-capital hq-by-rove 24hc samana-business-hub'.split()
best=C.Counter(); last=0
def take(ns,ex):
    low='9'
    for rows in ex.map(page,ns):
        low=min(low,min(r[1] for r in rows))
        for k,c in C.Counter(rows).items(): best[k]=max(best[k],c)
    return low
with P(4) as ex:
    while last<220:
        low=take(range(last+1,last+9),ex); last+=8
        if low<START: break
    else: sys.exit('period not covered: change nothing')
    one=sum(best.values())
    def own(slug):
        c=C.Counter()
        for n in range(1,40):
            rows=page(n,slug)
            for k,m in C.Counter(rows).items(): c[k]=max(c[k],m)
            if len(rows)<25 or min(r[1] for r in rows)<START: break
        return c
    for c in ex.map(own,OWN):
        for k,m in c.items(): best[k]=max(best[k],m)
print('pages',last,'sales',one,'with building pages',sum(best.values()))
R=[r for r in best.elements() if r[4] and START<=r[1]<=str(END)]
L=['Lumena Alta by Omniyat','Lumena By Omniyat','Christian A. Rockefeller Tower','Berkeley Tower']
B={('gradeA','bay'):L,('gradeA','lagoons'):['Piazza Roma Tower A','Piazza Roma Tower B'],('gradeA','motor'):['O1ne District - Dawn'],
('smaller','sufouh'):['Shahrukhz By Danube'],('smaller','bay'):L+['Burj Capital','Hq By Rove'],('smaller','health'):['24hc'],
('smaller','jaddaf'):['Binghatti Spectre-A','Binghatti Spectre-B'],('smaller','arabia'):['The Yards Plaza by BEYOND - Building '+c for c in 'ABCD'],
('smaller','jebel'):['Samana Business Hub','Raw District 2 By Imtiaz - Offices']}
D=json.load(open(F,encoding='utf-8')); few=[]
for (k,i),names in B.items():
    v=[r for r in R if r[0] in names and (r[2]>=2000)==(k=='gradeA')]
    a=next((a for a in D[k] if a['id']==i),None)
    if a is None: continue
    if len(v)<10: few.append((a['name'],len(v))); D[k].remove(a); continue
    new=round(sum(r[3] for r in v)/sum(r[2] for r in v)/10)*10
    print(k,a['name'],a['aed'],'->',new,f'{new/a["aed"]-1:+.0%}',len(v),'sales','CHECK' if abs(new/a['aed']-1)>.15 else '')
    a.update(aed=new,size=round(st.median(r[2] for r in v)/10)*10,sales=len(v))
if few: print('REMOVED, fewer than 10 sales:',few)
if len(few)>2 or not D['gradeA'] or not D['smaller']: sys.exit('too many locations without sales: nothing written')
for k in ('gradeA','smaller'): D[k].sort(key=lambda a:-a['aed'])
D['from'],D['updated']=START,str(END)
json.dump(D,open(F,'w',encoding='utf-8'),ensure_ascii=False,indent=1); print('written',START,END)
if '-v' in sys.argv: print(C.Counter(r[0] for r in R if r[0] in {n for v in B.values() for n in v}))
