"""Exploratory after viewing test: equal visibility opportunity by known history."""
from replay import *
def run_sensitivity(raw):
    a,_=design(raw)
    z=predict(a[a.day<='2016-05-25'],a[a.day.between('2016-05-30','2016-06-08')])
    out={}
    for k in (50,100,200):
        days=[]
        for day,g in z.groupby('day'):
            fresh=g[g.seen==0]; known=g[g.seen>0]
            n=round(k*len(fresh)/len(g))
            first=pick(fresh,'boost',n)
            back=pick(known,'boost',k-n)
            combined=pd.concat([first,back])
            assert len(combined)==k and combined.who.is_unique
            days.append(dict(date=str(day.date()),zero_history_slots=n,zero_history_hits=int(first.y.sum()),hits=int(combined.y.sum())))
        out[str(k)]={x:sum(d[x] for d in days) for x in ('zero_history_slots','zero_history_hits','hits')}
        out[str(k)]['daily']=days
    return out
if __name__=='__main__':
    out=run_sensitivity(load(sys.argv[1] if len(sys.argv)>1 else None))
    (ROOT/'coverage.json').write_text(json.dumps(out,indent=2)+'\n')
    for k,r in out.items():print(k,{a:b for a,b in r.items() if a!='daily'})
