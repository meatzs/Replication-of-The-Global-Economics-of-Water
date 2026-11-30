"""Debaere (2014): selected replication and domestic water needs sensitivity.
Run: python replication.py [--data water.dta] [--out results]
Requires numpy, pandas, scipy, statsmodels, matplotlib. No raw data modifications.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
import argparse, platform, hashlib, json
from pathlib import Path
import numpy as np
import pandas as pd
import scipy
from scipy import stats
import statsmodels.api as sm
from statsmodels.stats.sandwich_covariance import cov_cluster, cov_cluster_2groups
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

WATER = ['di_win1','di_ind_win1','di_win1_grbl','di_ind_win1_grbl']
CONTROLS=['capital_atkap','skill_athk','land']
# Published coefficients and SEs in order: water, capital, skill, land, contractability (if included).
PUBLISHED={
 'T2(1)':([.042,.11,.24,.21],[.021,.062,.042,.144]),
 'T2(2)':([.051,.11,.24,.19],[.024,.062,.041,.142]),
 'T2(4)':([.047,.11,.24,.19],[.023,.062,.042,.142]),
 'T2(8)':([.043,.23,.15,.18,.38],[.021,.072,.039,.138,.061]),
 'T3(3)':([.044,.11,.24,.21],[.019,.062,.041,.144]),
 'T3(4)':([.041,.11,.24,.21],[.018,.062,.042,.144])}

def log_positive(s):
    return np.log(s.astype(float).where(s>0))

def prepare(d):
    d=d.copy()
    # Stata g stores float by default; calculations double then cast to float32.
    for v in WATER:
        d['w_'+v]=(log_positive(d.renewable_p)*d[v]).astype('float32')
        if v.startswith('di_ind'):
            x=d['w_'+v].copy(); sel=d.agriculture.eq(1)&d.wf_grbl_ratio_nomiss.notna()
            x.loc[sel]=(log_positive(d.loc[sel,'renewable_p'])*d.loc[sel,v]*d.loc[sel,'wf_grbl_ratio_nomiss']).astype('float32')
            d['adj_'+v]=x
    d['land']=(log_positive(d.arable_1997p)*d.land_s).astype('float32')
    # renewable_p = renew_p / 1000, i.e. thousands of m3 per capita per year.
    assert np.allclose(d.renewable_p*1000,d.renew_p,equal_nan=True,rtol=1e-6)
    for daily in (50,100):
        m=daily*365/1000 # m3 per person per year
        d[f'needs{daily}']=(log_positive(d.renewable_p.astype(float)-m/1000)*d.di_ind_win1_grbl).astype('float32')
    return d

def fit(d, name, water, controls, common=None):
    variables=[water]+controls
    a=d.loc[:,['iso','io1997','lnxci']+variables].replace([np.inf,-np.inf],np.nan).dropna()
    if common is not None:
        assert common.isin(a.index).all(), 'Common sample would be lost'
        a=a.loc[common]
    raw=a[['lnxci']+variables].astype(float)
    z=(raw-raw.mean())/raw.std(ddof=1)
    c=pd.factorize(a.iso)[0]; i=pd.factorize(a.io1997)[0]
    # Explicit dummy OLS, retaining all rows, including any singleton cells.
    fe=pd.get_dummies(a[['iso','io1997']],drop_first=True,dtype=float)
    X=sm.add_constant(pd.concat([z[variables],fe],axis=1),has_constant='add')
    model=sm.OLS(z.lnxci,X).fit(method='qr')
    # Reproduce regress.do's 3 separate Stata cluster covariances, incl. CR1 correction.
    pair=pd.factorize(pd.MultiIndex.from_arrays([c,i]))[0]
    vc=cov_cluster(model,c); vi=cov_cluster(model,i); vp=cov_cluster(model,pair)
    cov=vc+vi-vp
    # Independent numerical check against statsmodels' built-in two-way clustering.
    check,_,_=cov_cluster_2groups(model,c,i,use_correction=True)
    assert np.allclose(cov,check,rtol=1e-9,atol=1e-10)
    idx=np.arange(1,len(variables)+1)
    b=model.params.iloc[idx].to_numpy(); se=np.sqrt(np.diag(cov)[idx]); df=min(len(np.unique(c)),len(np.unique(i)))-1
    p=2*stats.t.sf(np.abs(b/se),df)
    # Verify standardized slopes independently by unstandardizing and comparing to direct raw OLS.
    rawX=sm.add_constant(pd.concat([raw[variables],fe],axis=1),has_constant='add')
    rawfit=sm.OLS(raw.lnxci,rawX).fit(method='qr')
    b_raw=rawfit.params.iloc[idx].to_numpy()
    assert np.allclose(b,b_raw*raw[variables].std(ddof=1).to_numpy()/raw.lnxci.std(ddof=1),rtol=1e-6,atol=1e-8)
    names=['Water','Capital','Skilled labor','Land']+(['Contractability'] if len(controls)==4 else [])
    out=pd.DataFrame({'model':name,'term':names,'beta':b,'se':se,'p':p,'ci_low':b-stats.t.ppf(.975,df)*se,'ci_high':b+stats.t.ppf(.975,df)*se,'raw_beta':b_raw,'n':len(a),'countries':len(np.unique(c)),'industries':len(np.unique(i)),'r2':model.rsquared,'df':df})
    return out,a.index

def figure(d,out):
    # Published caption: direct green+blue intensity deciles and 4,924 m3 cutoff.
    # Supplied dataset contains the original decile variable. No zero-export exclusion.
    f=d.dropna(subset=['renew_p','decile_win_grbl','xci']).copy()
    f['rich_exports']=f.xci.where(f.renew_p>4924,0).astype(float)
    f['xci']=f.xci.astype(float)
    g=f.groupby('decile_win_grbl').agg(total_exports=('xci','sum'),rich_exports=('rich_exports','sum'),industries=('io1997','nunique'))
    g['share']=g.rich_exports/g.total_exports; g.index.name='decile';g.to_csv(out/'figure1_data.csv')
    fig,ax=plt.subplots(figsize=(7.1,3.55)); ax.plot(g.index*10,g.share,marker='o',linewidth=2); ax.set(xlabel='Decile of direct green and blue water intensity',ylabel='Share of exports',xticks=np.arange(10,101,10),ylim=(.30,.60));ax.grid(axis='y',alpha=.3);fig.tight_layout();fig.savefig(out/'figure1.png',dpi=220);plt.close(fig)
    return g,{'countries':f.iso.nunique(),'industries':f.io1997.nunique(),'abundant_countries':f.loc[f.renew_p>4924,'iso'].nunique(),'zero_export_countries':int((f.groupby('iso').xci.sum()==0).sum())}

def main():
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,default=Path(__file__).resolve().parents[1]/'data'/'water.dta');p.add_argument('--out',type=Path,default=Path(__file__).resolve().parents[1]/'results');args=p.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    original=pd.read_stata(args.data,convert_categoricals=False); d=prepare(original); assert not d.duplicated(['iso','io1997']).any()
    specs=[('T2(1)','w_di_win1',CONTROLS),('T2(2)','w_di_ind_win1',CONTROLS),('T2(4)','w_di_ind_win1_grbl',CONTROLS),('T2(8)','w_di_ind_win1_grbl',CONTROLS+['frac_lib_diff_int']),('T3(3)','adj_di_ind_win1',CONTROLS),('T3(4)','adj_di_ind_win1_grbl',CONTROLS)]
    results=[]; samples={}
    for name,w,c in specs:
        r,s=fit(d,name,w,c);results.append(r);samples[name]=s
    common=samples['T2(4)']; ext=[results[2].assign(model='0 L/day')]
    for daily in (50,100):
        r,_=fit(d,f'{daily} L/day',f'needs{daily}',CONTROLS,common);ext.append(r)
    rep=pd.concat(results,ignore_index=True); ex=pd.concat(ext,ignore_index=True)
    comp=[]
    for name,(bs,ses) in PUBLISHED.items():
        a=rep[rep.model==name].copy();a['published_beta']=bs;a['published_se']=ses;a['delta_beta']=a.beta-a.published_beta;a['delta_se']=a.se-a.published_se;comp.append(a)
    comparison=pd.concat(comp,ignore_index=True)
    for df,name in [(rep,'replication_results'),(ex,'extension_results'),(comparison,'published_comparison')]:df.to_csv(args.out/f'{name}.csv',index=False)
    g,figaudit=figure(d,args.out)
    audit={'data_sha256':hashlib.sha256(args.data.read_bytes()).hexdigest(),'rows':len(d),'columns_original':len(original.columns),'countries':d.iso.nunique(),'industries':d.io1997.nunique(),'baseline_min_water_m3':float(d.loc[common,'renew_p'].min()),'baseline_min_country':d.loc[common].sort_values('renew_p').iso.iloc[0],'baseline_zero_or_negative_at_100L':int((d.loc[common,'renew_p']<=36.5).sum()),'same_samples':all(s.equals(common) for s in samples.values()),'within_industry_unique_max':{v:int(d.groupby('io1997')[v].nunique().max()) for v in WATER},'figure':figaudit,'versions':{'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'scipy':scipy.__version__,'statsmodels':sm.__version__,'matplotlib':matplotlib.__version__},'verification':'Every model: three-cluster covariance equals statsmodels two-way covariance; raw vs standardized OLS slopes agree.'}
    (args.out/'audit.json').write_text(json.dumps(audit,indent=2))
    print(comparison[['model','term','beta','se','p','n','countries','industries','r2','delta_beta','delta_se']].to_string(index=False,float_format=lambda x:f'{x:.6f}'))
    print('\nEXTENSION\n',ex[ex.term=='Water'].to_string(index=False));print('\nFIGURE\n',g.to_string());print(json.dumps(audit,indent=2))
if __name__=='__main__':main()
