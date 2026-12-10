"""Generate narration using verified MongoDB aggregation outputs."""
from pathlib import Path
import json,csv
ROOT=Path(__file__).resolve().parents[1]
r=json.loads((ROOT/'reports/gold_results.json').read_text())
a=json.loads((ROOT/'reports/cleaning_audit.json').read_text())
with (ROOT/'data/raw/taxi_zone_lookup.csv').open() as f:
    zones={int(x['LocationID']):x['Zone'] for x in csv.DictReader(f)}
peak=max(r['hourly'],key=lambda x:x['trips'])
zone=max(r['pickup_zones'],key=lambda x:x['trips'])
short,long=r['distance_bands'][0],r['distance_bands'][-1]
script=f'''NYC YELLOW TAXI ANALYTICS WITH MONGODB
Suggested pace: approximately 120–130 words per minute, with short pauses for demonstrations.

[0:00 — Show notebook title and architecture]
Hello, my name is Jiahao Hu. For my Big Data Tools and Techniques final project, I built a reproducible taxi analytics pipeline using MongoDB and Python. My questions are: when is sampled taxi demand highest, which pickup zones are busiest, and how does average fare change with trip distance?

I chose MongoDB because it stores flexible documents, supports indexes, and can calculate analytical summaries through native aggregation pipelines. The project uses MongoDB Atlas, where I verified a three-member replica set. That provides replication and redundancy. This project does not claim to demonstrate sharding or a performance benchmark.

[0:45 — Show source, sampling and Bronze collection]
The data comes from the New York City Taxi and Limousine Commission. I downloaded the January 2025 yellow taxi Parquet file, containing {a['source_rows']:,} rows and {a['source_columns']} columns. To keep the demonstration manageable on the free database tier, I selected a reproducible random sample of 100,000 rows with seed forty-two. Sampling from the entire file avoids taking only the earliest records.

The pipeline follows three layers: Bronze, Silver, and Gold. Bronze stores the sampled original values in MongoDB, including missing values. Here I show the source dimensions, a stored document, and the database document count. The MongoDB identifier is technical metadata and is not one of the twenty source columns. The original file checksum is recorded so the source version can be verified.

[1:35 — Show cleaning audit and Silver collection]
Silver contains the cleaned analytical population. I checked for exact duplicate rows; this sample contained zero. I also counted missing values in every field. Optional missing values, such as passenger count, are retained as null rather than replaced with invented numbers.

For this analysis, I keep January trips paid by card or cash, with known pickup and drop-off zones, positive fares and total charges, duration between one and one hundred eighty minutes, and distance greater than zero and no more than one hundred miles.

These are documented analytical choices. An excluded record is not necessarily an impossible trip. For example, I exclude other payment categories to keep the analysis focused on completed paid trips.

The audit reports removals sequentially, so each excluded row is counted once. After cleaning, {a['silver_rows']:,} records remain, comfortably above the required fifty thousand. The Silver collection also includes useful derived fields such as pickup hour and trip duration.

[2:45 — Show native aggregation pipeline and Gold collections]
Gold contains summaries computed inside MongoDB. In the hourly pipeline, the group stage groups trips by pickup hour. Sum counts trips, average calculates mean charges and duration, and sort orders the output. Other pipelines group records by pickup zone, calendar date, and distance band.

The results are stored as Gold collections. I verify that the trip counts across every grouping add up to the Silver collection count. Python then reads these results to create the visualizations.

[3:35 — Show dashboard]
In the cleaned sample, the busiest pickup hour is {peak['_id']}:00, with {peak['trips']:,} trips. The top pickup zone is {zones.get(int(zone['_id']),str(zone['_id']))}, with {zone['trips']:,} trips. These findings identify where and when activity is concentrated within the sample; they are not full-city trip totals.

For trips up to two miles, the average metered fare is {short['average_fare']:.2f} dollars. For trips over ten miles, it is {long['average_fare']:.2f} dollars. The distance-band chart makes this comparison easy to see. The daily chart shows how sampled trip counts vary throughout January.

[4:40 — Show README and close]
There are several limitations. This is one month of observational data, the analysis uses a sample, and cleaning choices affect which trips are represented. Charges are not driver profit. Cash tips are not captured in the source data, so I do not compare cash and card tipping as if both were fully measured. None of these associations establishes causation.

The repository contains the notebook, download and cleaning code, MongoDB pipelines, figures, dependency versions, and reproducibility instructions. Credentials are kept outside the published files. A useful next step would be to repeat the same pipeline across multiple months and check whether the hourly and geographic patterns remain stable. Thank you.
'''
(ROOT/'reports/video_script.txt').write_text(script)
print('Narration words:',len(script.split()))
