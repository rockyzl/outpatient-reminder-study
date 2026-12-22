"""Retrospective diagnostics. Original frozen primary run and selection remain unchanged."""
from replay import (load, design, evaluate, predict, X, pick, quality, ROOT, json, sys,
                    HistGradientBoostingClassifier, brier_score_loss, np)
def checks(raw):
    z,_=design(raw)
    refit=z[z.day<='2016-05-25']
    test=z[z.day.between('2016-05-30','2016-06-08')]
    t=predict(refit,test)
    def train_ordered(rows):
        arg=rows.sort_values(['day','tie'])
        model=HistGradientBoostingClassifier(max_iter=75,max_leaf_nodes=9,min_samples_leaf=70,
           learning_rate=.075,l2_regularization=2.,random_state=42,early_stopping=False)
        model.fit(arg[X],arg.y)
        return model.predict_proba(test[X])[:,1]
    t['ordered']=train_ordered(refit)
    assert np.array_equal(t.ordered,train_ordered(refit.iloc[::-1]))
    subsets={}
    for name,mask in [('single',t.visits.eq(1)),('multiple',t.visits.gt(1))]:
        q=t[mask]
        summary={'eligible':len(q),'all_missed':int(q.y.sum())}
        for m in ['lead','history','boost']:
            d=[pick(g,m,100) for _,g in t.groupby('day')]
            counts=[s.loc[s.index.isin(q.index)] for s in d]
            summary[m]={'selected':sum(map(len,counts)),'hits':sum(int(c.y.sum()) for c in counts)}
        subsets[name]=summary
    for m in ['lead','history','boost']:
        assert sum(r[m]['selected'] for r in subsets.values())==800
        assert sum(r[m]['hits'] for r in subsets.values())==evaluate(t,100,'boost')['counts'][m]
    def constant(rate): return round(float(brier_score_loss(t.y,np.full(len(t),rate))),6)
    return dict(prior_rate=round(float(refit.y.mean()),6),prior_constant_brier=constant(refit.y.mean()),
      hindsight_constant_brier=constant(t.y.mean()),original=quality(t,'boost'),ordered=quality(t,'ordered'),
      ordered_reversed_input_match=True,ordered_hits={str(k):evaluate(t,k,'ordered')['counts'] for k in (50,100,200)},
      original_list_by_visits=subsets)
if __name__=='__main__':
    r=checks(load(sys.argv[1] if len(sys.argv)>1 else None))
    (ROOT/'stress.json').write_text(json.dumps(r,indent=2)+'\n')
    print(r)
