"""Download official TLC data and prepare a reproducible sample and cleaning audit."""
from pathlib import Path
import hashlib
import json
import urllib.request
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
URL = 'https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-01.parquet'

def prepare():
    raw = ROOT / 'data/raw/yellow_tripdata_2025-01.parquet'
    raw.parent.mkdir(parents=True, exist_ok=True)
    if not raw.exists():
        temp = raw.with_suffix('.part')
        urllib.request.urlretrieve(URL, temp)
        temp.rename(raw)
    source = pq.ParquetFile(raw)
    # Sampling across the entire month avoids taking only the beginning of the file.
    frame = pd.read_parquet(raw)
    bronze = frame.sample(n=100_000, random_state=42).reset_index(drop=True)
    del frame
    silver = bronze.drop_duplicates().copy()
    audit = {'source_url': URL, 'source_sha256': hashlib.sha256(raw.read_bytes()).hexdigest(),
             'source_rows': source.metadata.num_rows, 'source_columns': len(source.schema_arrow.names),
             'sample_rows': len(bronze), 'sample_columns': len(bronze.columns), 'seed': 42,
             'missing_before': bronze.isna().sum().to_dict(),
             'exact_duplicates_removed': len(bronze)-len(silver), 'sequential_exclusions': {}}
    def keep(name, mask):
        nonlocal silver
        audit['sequential_exclusions'][name] = int((~mask).sum())
        silver = silver.loc[mask].copy()
    critical = ['tpep_pickup_datetime','tpep_dropoff_datetime','trip_distance',
                'fare_amount','total_amount','PULocationID','DOLocationID','payment_type']
    keep('missing_required_fields', silver[critical].notna().all(axis=1))
    keep('outside_january_2025', silver.tpep_pickup_datetime.between('2025-01-01','2025-02-01', inclusive='left'))
    silver['duration_minutes'] = (silver.tpep_dropoff_datetime-silver.tpep_pickup_datetime).dt.total_seconds()/60
    keep('duration_not_in_1_to_180_minutes', silver.duration_minutes.between(1,180))
    keep('distance_not_in_0_to_100_miles', silver.trip_distance.gt(0)&silver.trip_distance.le(100))
    keep('nonpositive_fare_or_total', silver.fare_amount.gt(0)&silver.total_amount.gt(0))
    keep('not_paid_by_card_or_cash', silver.payment_type.isin([1,2]))
    keep('unknown_pickup_or_dropoff_zone', silver.PULocationID.between(1,263)&silver.DOLocationID.between(1,263))
    # Optional unknown fields stay null, avoiding invented passenger counts or tip amounts.
    silver['pickup_hour'] = silver.tpep_pickup_datetime.dt.hour
    silver['pickup_date'] = silver.tpep_pickup_datetime.dt.strftime('%Y-%m-%d')
    silver['pickup_weekday'] = silver.tpep_pickup_datetime.dt.day_of_week
    silver['passenger_count_missing'] = silver.passenger_count.isna()
    audit['silver_rows'] = len(silver)
    audit['silver_columns'] = len(silver.columns)
    assert len(silver) >= 50_000
    assert audit['sample_rows']-audit['exact_duplicates_removed']-sum(audit['sequential_exclusions'].values()) == len(silver)
    for label, data in [('bronze',bronze),('silver',silver)]:
        data.to_parquet(ROOT / f'data/processed/{label}.parquet', index=False)
    (ROOT/'reports/cleaning_audit.json').write_text(json.dumps(audit,indent=2))
    print(json.dumps(audit,indent=2))
    return audit

if __name__ == '__main__':
    prepare()
