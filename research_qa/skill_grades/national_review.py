"""Use private research inputs. Only the national aggregate Markdown is publishable."""
from pathlib import Path
import sys,json
import numpy as np
import pandas as pd
from bayes_review import panel,SKILLS

LABELS='3PT Shooting|3PT Threat|Finishing|Midrange & Touch|Shot Making|Rim Pressure|Shot Creation|Playmaking|Shot Selection|Decision Making|Ball Security|Off-Ball Offense|Screening & Rolling|Post Scoring|Perimeter Defense|Interior Defense|Rim Protection|Defensive Disruption|Offensive Rebounding|Defensive Rebounding'.split('|')


def run(d,old,new):
    a,g,history,pos,inputs,_=panel(d,old,new)
    roster=json.loads((old/'data/roster_2027_advanced.json').read_text())
    classes=json.loads((d/'class.json').read_text())['players']
    teams=json.loads((d/'team.json').read_text())['teams']['2026']
    names={str(i)+':'+str(t):name for i,name,t,*_ in roster['players']}
    assert set(names)==set(inputs) and g.shape==(5587,20)
    df=pd.DataFrame(g,columns=SKILLS,index=list(inputs))
    meta=[]
    for key in inputs:
        i,t=key.split(':')
        year,team=classes.get(i,('Unknown',None))
        meta.append([names[key],roster['teams'][t],teams.get(t,{}).get('conference','Unknown'),
                     year if str(team)==t else 'Unknown'])
    m=pd.DataFrame(meta,index=df.index,columns=['Player','Team','Conference','Class'])
    m['Position']=pos
    m['Prior']=history
    x=a[:,:2].sum(axis=1)
    x[:,9]=[p['decision'] for p in inputs.values()]
    x[:,12:16]=[[s[3] or [0,0] for s in p['series']] for p in inputs.values()]
    m['Minutes']=x[:,1,1].astype(int)
    m['3PM']=x[:,0,0].astype(int)
    m['3PA']=x[:,0,1].astype(int)
    est=m.Minutes>=150
    ks=m.Team.eq('Kansas State Wildcats')
    big=m.Conference.eq('Big 12')
    assert ks.sum()==14 and m[big].Team.nunique()==16
    high=m.Conference.isin(['Big 12','Big East','Big Ten','ACC','SEC'])
    low=m.Conference.isin(['SWAC','MEAC','NEC'])
    groups={'National':est,'K-State':ks,'K-State 150+':ks&est,'Big 12':big&est,'Power five':high&est,'SWAC MEAC NEC':low&est,
            'Transfer':est&(history=='transfer'),'Freshman':est&m.Class.eq('FR'),
            'Zero minutes':m.Minutes==0,'1–59':m.Minutes.between(1,59),'60–149':m.Minutes.between(60,149)}
    for col in ['Position','Conference','Class','Prior']:
        for value in sorted(m[col].unique()):
            groups[col+' '+value]=est&m[col].eq(value)
    report=['# National grade review','',
            'Frozen development grades, December 10–11, 2026. Established means 150+ minutes. The 25 players at each end are selected by grade, then minutes and roster key. Ties can extend beyond the 25th spot. The final column counts grades of 90+ below 60 minutes across all profiles.','',
            '|Skill|Bottom 25 range|Median|Top 25 range|At 55|90+|90+ under 60 min|','|---|---|---|---|---|---|---|']
    private=m.join(df)
    private[ks].sort_values('Minutes',ascending=False).to_csv(d/'wildcats.csv')
    private[big&est].sort_values(['Team','Minutes'],ascending=[True,False]).to_csv(d/'conference.csv')
    tails=[]
    flags=[]
    for j,s in enumerate(SKILLS):
        y,n=x[:,j].T
        v=df[s]
        pool=private[est].copy()
        pool['key']=pool.index
        pool['component denominator']=n[est]
        rate=np.divide(y,n,out=np.full_like(y,np.nan),where=n>0)
        pool['component rate']=rate[est]
        bands=[]
        for top in [False,True]:
            cut=pool.sort_values([s,'Minutes','key'],ascending=[not top,False,True]).head(25)
            bands.append(f'{cut[s].min()}–{cut[s].max()}')
            tails.append(cut.assign(Skill=s,End='Top' if top else 'Bottom'))
        assert bands and len(pool)>50
        report.append(f'|{LABELS[j]}|{bands[0]}|{v[est].median():g}|{bands[1]}|{(v[est]==55).sum()}|{(v[est]>=90).sum()}|{((v>=90)&(m.Minutes<60)).sum()}|')
        eligible=est&(n>=np.median(n[est&(n>0)]))
        pct=pd.Series(rate,index=df.index)[eligible].rank(pct=True)
        gap=v[eligible].rank(pct=True)-pct
        out=private.loc[gap.index,['Player','Team','Minutes',s]].rename(columns={s:'Grade'})
        flags.append(out.assign(Skill=s,Gap=gap,Rate=rate[eligible],Exposure=n[eligible]))
    extremes=pd.concat(tails)
    assert len(extremes)==1000 and not extremes.duplicated(['Skill','key']).any()
    extremes.to_csv(d/'extremes.csv',index=False)
    audit=pd.concat(flags).sort_values('Gap',key=abs,ascending=False)
    audit.to_csv(d/'audit.csv')
    report+=['','## Cohort medians','',
             'Established players unless minutes are specified. K-State includes all roster members. Conference uses the 2025–26 affiliation of the current team. Realignment can affect comparisons. The five leagues are ACC, Big East, Big Ten, Big 12 and SEC. The three smaller leagues are an illustrative comparison only. Except for the K-State rotation, groups under ten omitted. Columns follow the skill order above.','',
             '|Group|N|'+'|'.join(str(i) for i in range(1,21))+'|','|---' * 22+'|']
    for label,mask in groups.items():
        if mask.sum()>=10 or label=='K-State 150+':
            report.append(f'|{label}|{mask.sum()}|'+'|'.join(f'{v:g}' for v in df[mask].median())+'|')
    corr=df[est].corr(method='spearman')
    pairs=sorted([(abs(corr.iloc[i,j]),i,j) for i in range(20) for j in range(i)],reverse=True)
    report+=['','## Skill overlap','', 'Spearman correlations among established players. Includes the strongest ten absolute associations and the six prespecified pairs.','',
             '|Skill|Skill|Correlation|','|---|---|---|']
    for rank,(_,i,j) in enumerate(pairs):
        if rank<10 or (i,j) in [(1,0),(6,4),(5,2),(9,7),(16,15),(19,18)]:
            report.append(f'|{LABELS[i]}|{LABELS[j]}|{corr.iloc[i,j]:.3f}|')
    # Cohort checks
    past=pd.read_csv(d/'history.csv',dtype={'athlete_id':str})
    past=past[past.season<2027].groupby('athlete_id')[['minutes','three_pa']].sum()
    past=past.reindex([k.split(':')[0] for k in inputs]).fillna(0)
    small=m.Minutes.to_numpy()<60
    print('low high no history by skill',dict(zip(SKILLS,(g[small&(past.minutes.to_numpy()==0)]>=90).sum(axis=0).tolist())))
    print('zero high by skill',(g[m.Minutes==0]>=90).sum(axis=0))
    print('zero no history high',(g[(m.Minutes.to_numpy()==0)&(past.minutes.to_numpy()==0)]>=90).sum())
    print('threat <60 high with history',sum(small&(g[:,1]>=90)&(past.three_pa.to_numpy()>0)))
    print('sparse high ORB chances',np.quantile(x[small&(g[:,18]>=90),18,1],[0,.5,1]))
    print('KState established median',df[ks&est].median().tolist())
    print('power vs smaller threats',[(mask.sum(),round(m[mask]['3PM'].sum()/m[mask]['3PA'].sum(),3)) for mask in [high&est,low&est]])
    report+=['','## Underlying comparisons','',
             'Pooled component rates for the grade tails using the same inputs as the Bayesian review. Each row excludes slots without measured opportunities. Negative turnover rate rewards ball security. Rates are per minute for Threat, Pressure, Creation, Playmaking and Off-Ball Offense. Rim and disruption use shared lineup outcomes. These are descriptive checks on overlapping data.','',
             '|Skill|Bottom observed|Bottom rate|Top observed|Top rate|','|---|---|---|---|---|']
    for s in SKILLS:
        line=[LABELS[SKILLS.index(s)]]
        for end in ['Bottom','Top']:
            b=extremes[(extremes.Skill==s)&(extremes.End==end)]
            w=b['component denominator']
            line.extend([str((w>0).sum()),f"{(w*b['component rate']).sum()/w.sum():.4f}" if w.sum() else '—'])
        report.append('|'+'|'.join(line)+'|')
    (d/'national.md').write_text('\n'.join(report)+'\n')
    print('est,KS,Big12,FR,transfers',*[int(groups[k].sum()) for k in ('National','K-State','Big 12','Freshman','Transfer')])
    print('extreme slots, unique, short high, no min high',len(extremes),extremes.key.nunique(),(g[m.Minutes<60]>=90).sum(),(g[m.Minutes==0]>=90).sum())
    print('class missing',sum(m.Class=='Unknown'),'minutes',sum(m.Minutes==0))
    assert len(pairs)==190 and np.isfinite(corr.to_numpy()).all()


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
