import matplotlib.pyplot as p,json
from matplotlib.ticker import FuncFormatter
r=json.load(open('results.json'))
p.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':'#c4bcce','axes.titleweight':'bold','text.color':'#281941','ytick.color':'#594d66','xtick.color':'#594d66'})
f,(a,b)=p.subplots(1,2,figsize=(12,4.8))
f.subplots_adjust(left=.09,right=.97,top=.75,bottom=.20,wspace=.36)
f.text(.04,.91,'What changes when the roster budget grows?',fontsize=18,weight='bold')
f.text(.04,.837,'Kansas State  /  2027–28  •  Base inflation  •  December 30, 2026 late feed  •  4,722 eligible players',fontsize=10)
a.set_title('Change per $1M of additional budget',loc='left',pad=12)
for j,row in enumerate(r['current'][::-1]):
 v=row['change']/1000
 a.barh(j,v,color='#512888' if v>0 else '#b54733',height=.6)
 a.text(v+(4 if v>0 else -4),j,f'{v:+.0f}K',ha='left' if v>0 else 'right',va='center')
a.set_xlim(-115,220);a.set_yticks(range(6),[t['name'] for t in r['current'][::-1]]);a.axvline(0,color='#92859f');a.set_xticks([])
b.set_title('Unavailable because raw value is negative',loc='left',pad=12)
t=r['levels']['base']['table'][2:]
b.bar([str(v['b']) for v in t],[v['missing']/4722*100 for v in t],color='#512888',width=.63)
for j,v in enumerate(t):b.text(j,v['missing']/4722*100+1.2,f"{v['missing']:,}",ha='center')
b.set_ylim(0,70);b.yaxis.set_major_formatter(FuncFormatter(lambda x,_:f'{x:.0f}%'));b.set_xlabel('Roster budget ($ millions)')
f.text(.04,.043,'Left uses inferred assigned minutes. Right uses feed roles and minutes. Below $8.17M, the Base model cannot quote any player.',fontsize=9)
p.savefig('budget.png',dpi=160)
