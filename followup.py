"""Exploratory paired checks requested after the primary results. Aggregate output only."""
from replay import ROOT, design, predict, pick, load, json, pd, sys
def explore(raw):
    all_rows,_=design(raw)
    train=all_rows[all_rows.day<='2016-05-25']
    days=all_rows[all_rows.day.between('2016-05-30','2016-06-08')]
    scored=predict(train,days)
    frozen=json.loads((ROOT/'measured.json').read_text())
    previous=json.loads((ROOT/'coverage.json').read_text())
    by_capacity={}
    for k in (50,100,200):
        d=[]
        for date,g in scored.groupby('day'):
            unknown=g[g.seen.eq(0)]
            known=g[g.seen.gt(0)]
            n=round(k*len(unknown)/len(g))
            record=dict(date=str(date.date()),unknown=len(unknown),unknown_misses=int(unknown.y.sum()),reserved=n)
            for method in ('history','boost'):
                before=pick(g,method,k)
                inside=pick(known,method,k-n)
                outside=pick(unknown,method,n)
                after=pd.concat((inside,outside))
                assert after.who.is_unique and len(after)==k and set(inside.who)<=set(before.who)
                record[method]=dict(original=int(before.y.sum()),without_history=int(before.seen.eq(0).sum()),
                     hits=int(after.y.sum()),gained=int(outside.y.sum()),given_up=int(before.y.sum()-inside.y.sum()))
                assert record[method]['original']==frozen['capacity'][str(k)]['daily'][len(d)][method]
            assert record['boost']['hits']==previous[str(k)]['daily'][len(d)]['hits']
            d.append(record)
        total={m:{key:sum(r[m][key] for r in d) for key in d[0][m]} for m in ('history','boost')}
        diff=[r['boost']['original']-r['history']['original'] for r in d]
        omits=[sum(diff)-x for x in diff]
        total.update({key:sum(r[key] for r in d) for key in ['unknown','unknown_misses','reserved']})
        total['leave_one_date_out_range']=[min(omits),max(omits)]
        assert total['unknown']==8745 and total['unknown_misses']==2242
        by_capacity[str(k)]={'all':total,'daily':d}
    # Fictional people, one eligible appointment each on a Thursday. No identifier or real profile.
    cases=pd.DataFrame([dict(day=pd.Timestamp('2016-06-02'),longest=l,shortest=l,visits=1,dow=3,seen=s,missed=m,rate=(m+1)/(s+4)) for l,s,m in [(40,3,0),(7,3,2),(20,0,0)]])
    demo=predict(train,cases)[['longest','seen','missed','rate','boost']].round(6).to_dict('records')
    return dict(capacity=by_capacity,fictional_examples=demo)
if __name__=='__main__':
    res=explore(load(sys.argv[1] if len(sys.argv)>1 else None))
    (ROOT/'followup.json').write_text(json.dumps(res,indent=2)+'\n')
    print(res['fictional_examples'])
    for k,r in res['capacity'].items():print(k,r['all'])
