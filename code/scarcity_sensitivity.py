"""Country-level marginal sensitivity diagnostic, using V1 regression outputs.
Run after replication.py: python scarcity_sensitivity.py
No separate country-specific effects are estimated. The calculation compares
raw slope estimates for a difference in industry water intensities, holding FE fixed.
"""
from pathlib import Path
import argparse
import pandas as pd
import numpy as np
from replication import prepare, CONTROLS

def main():
    p=argparse.ArgumentParser(); root=Path(__file__).resolve().parents[1]
    p.add_argument('--data',type=Path,default=root/'data'/'water.dta')
    p.add_argument('--results',type=Path,default=root/'results')
    p.add_argument('--out',type=Path,default=root/'results'/'scarcity_sensitivity.csv')
    a=p.parse_args()
    d=prepare(pd.read_stata(a.data,convert_categoricals=False))
    sample=d[['iso','io1997','lnxci','w_di_ind_win1_grbl']+CONTROLS].replace([np.inf,-np.inf],np.nan).dropna()
    assert len(sample)==11465
    c=d.loc[sample.index].groupby('iso').renew_p.agg(['first','nunique'])
    assert c['nunique'].eq(1).all() and len(c)==68
    c=c.rename(columns={'first':'water_m3'}).drop(columns='nunique').sort_values('water_m3').astype(float)
    c['scarce_below_1500']=c.water_m3<1500
    e=pd.read_csv(a.results/'extension_results.csv'); b=e[e.term.eq('Water')].set_index('model').raw_beta
    for daily in (50,100):
        m=daily*365/1000
        assert (c.water_m3>m).all()
        c[f'deduct_pct_{daily}']=100*m/c.water_m3
        c[f'marginal_sensitivity_change_pct_{daily}']=100*((b[f'{daily} L/day']/b['0 L/day'])*c.water_m3/(c.water_m3-m)-1)
    c.to_csv(a.out)
    c.groupby('scarce_below_1500').agg(n=('water_m3','size'),median_change_50=('marginal_sensitivity_change_pct_50','median'),median_change_100=('marginal_sensitivity_change_pct_100','median')).to_csv(a.out.with_name('scarcity_group_summary.csv'))
    print(c.head(9).to_string());print(c.groupby('scarce_below_1500').agg(n=('water_m3','size'),median_change_50=('marginal_sensitivity_change_pct_50','median'),median_change_100=('marginal_sensitivity_change_pct_100','median')))
if __name__=='__main__': main()
