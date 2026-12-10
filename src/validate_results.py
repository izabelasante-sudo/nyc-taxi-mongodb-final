"""Independently reconcile MongoDB gold results against the local Silver data."""
from pathlib import Path
import json,math
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
s=pd.read_parquet(ROOT/'data/processed/silver.parquet')
r=json.loads((ROOT/'reports/gold_results.json').read_text())
s['distance_band']=pd.cut(s.trip_distance,[0,2,5,10,float('inf')],labels=['1: 0-2 miles','2: 2-5 miles','3: 5-10 miles','4: >10 miles']).astype(str)
checks=[]
for name,column,metrics in [
 ('hourly','pickup_hour',{'average_total':('total_amount','mean'),'average_duration':('duration_minutes','mean')}),
 ('pickup_zones','PULocationID',{'average_total':('total_amount','mean')}),
 ('daily','pickup_date',{'total_charges':('total_amount','sum')}),
 ('distance_bands','distance_band',{'average_fare':('fare_amount','mean'),'average_duration':('duration_minutes','mean')})]:
    expected=s.groupby(column).agg(trips=(column,'size'),**metrics)
    assert len(expected)==len(r[name])
    for row in r[name]:
        e=expected.loc[row['_id']]
        assert int(e.trips)==row['trips']
        for metric in metrics:
            assert math.isclose(float(e[metric]),row[metric],rel_tol=1e-10,abs_tol=1e-8),(name,row['_id'],metric)
    checks.append(f'{name}: all group counts and numerical measures match independent pandas calculations')
output={'status':'passed','silver_rows':len(s),'checks':checks}
(ROOT/'reports/validation.json').write_text(json.dumps(output,indent=2))
print(json.dumps(output,indent=2))
