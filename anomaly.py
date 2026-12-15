import pandas as pd

def detect(df, as_of=None):
    ref = pd.Timestamp(as_of) if as_of else df.created_at.max()
    resolved = df.loc[df.status.eq('Resolved'),'resolution_time_hrs'].dropna()
    q1,q3 = resolved.quantile([.25,.75])
    threshold = float(q3+1.5*(q3-q1)) if len(resolved) else None
    result=[]
    for r in df.itertuples():
        age=(ref-r.created_at).total_seconds()/3600
        reasons=[]
        if r.status=='Resolved' and threshold is not None and r.resolution_time_hrs>threshold: reasons.append('Resolution time above IQR upper fence')
        if r.status!='Resolved' and r.priority in ('High','Critical') and age>24: reasons.append('Unresolved high/critical ticket older than 24 hours')
        if pd.notna(r.resolution_time_hrs) and r.resolution_time_hrs<r.response_time_hrs: reasons.append('Resolution precedes first response: data quality issue')
        if reasons: result.append({'ticket_id':r.ticket_id,'priority':r.priority,'status':r.status,'age_hours':round(age,2),'resolution_time_hrs':None if pd.isna(r.resolution_time_hrs) else r.resolution_time_hrs,'reasons':'; '.join(reasons)})
    return {'as_of':str(ref),'iqr_threshold_hours':threshold,'count':len(result),'tickets':result}
