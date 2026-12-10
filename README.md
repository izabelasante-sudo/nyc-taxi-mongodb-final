# NYC Yellow Taxi: a MongoDB Medallion Pipeline

Big Data Tools and Techniques — Final Project, Fall 2026.

## Research questions

1. Which pickup hours and zones have the most trips in the sample?
2. How does average metered fare vary with distance?
3. How does sample trip volume vary across January?

## Data and reproducibility

Source: [NYC TLC trip records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page), January 2025 yellow taxis. The full source file is downloaded; 100,000 rows are sampled across the entire file using seed 42. The source checksum, dimensions and all cleaning counts are saved in `reports/cleaning_audit.json`.

The source dataset and the ingested sample have distinct row counts. Charts describe the cleaned sample, not full-city counts. Raw and processed data files are excluded from Git; the download script reproduces them.

## Architecture

Official Parquet → Bronze MongoDB collection (unaltered sampled values, nulls retained) → Python cleaning → Silver MongoDB collection → native MongoDB aggregation pipelines → Gold MongoDB collections → Matplotlib.

MongoDB stores documents, supports flexible schemas, and computes the gold summaries using native `$group`, `$set`, `$switch`, and `$sort` stages. Python handles ingestion, cleaning and visualization. No relational database is used.

The project connects to MongoDB Atlas. A live `hello` query verified a three-member replica set. This demonstrates a replicated deployment; it is not a sharded cluster or a claim of distributed query speedup. The notebook checks this topology without printing credentials.

## Run

Use Python 3.12. From this project directory:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env locally for the intended MongoDB connection.
python src/prepare.py
python src/database.py
python src/visualize.py
```

Validate aggregation results with `python src/validate_results.py`.

For an interactive recording, run `jupyter lab notebooks/nyc_taxi_final.ipynb` from the activated project environment. Alternatively, open the notebook in an editor with Jupyter support. The committed notebook retains executed outputs; re-running database cells reuses the existing project collections after checking their dimensions. To demonstrate fresh ingestion, show `src/database.py` and its verified console output, or choose a new versioned collection suffix and run the ingestion script. Never publish `.env` or connection credentials.

For Atlas, create a database user with `readWrite` on `nyc_taxi_final_2025`, allow your current client IP, and save the connection URI locally in `.env`. You can run `python src/configure_connection.py` to enter credentials without echoing the password. The database password differs from the Atlas website login.

Database collections have project-specific, versioned names. Re-running the same pipeline compares deterministic IDs and BSON-normalized values, inserts missing documents, and replaces changed documents without duplicating the sample. It does not drop databases. Use a new suffix when changing the sample or cleaning rules.

## Cleaning and limitations

- Remove exact duplicates across original fields.
- Remove missing critical fields and pickup times outside January 2025.
- Define the analysis population as paid card/cash trips with known zones, positive fare and total, duration 1–180 minutes, and distance greater than 0 and at most 100 miles.
- These duration/distance cutoffs are analytical choices, not official assertions that excluded trips are invalid.
- Record exclusion counts sequentially so totals reconcile; retain optional missing values as null, and flag missing passenger counts.
- Do not fabricate passenger counts or tips. Cash tips are absent from TLC records, so total charges are not a complete measure of driver earnings.
- This is observational analysis of one month's sample; associations do not establish causation.

## Deliverables and current status

- Data preparation and audit: executed successfully; 100,000 Bronze rows and 79,529 Silver rows.
- MongoDB ingestion, four native aggregation pipelines, and database-backed figures: executed successfully on Atlas. All Gold counts and numerical measures match independent pandas calculations (`reports/validation.json`).
- Notebook: all cells executed successfully and outputs saved.
- Final video: still to be recorded and uploaded as unlisted on YouTube. Use `reports/video_script.txt` (approximately 700 words) and `reports/video_run_of_show.txt`; rehearse to stay within 5–6 minutes.
- Publish scripts, notebook and documentation to a public GitHub repository; submit its URL and the video URL in Canvas.

Repository: https://github.com/izabelasante-sudo/nyc-taxi-mongodb-final

The personal screen recording, YouTube upload and Canvas submission remain pending.

## Verified findings

- Peak sampled pickup hour: 17:00, with 5,958 trips.
- Top pickup zone: Upper East Side South, with 4,185 trips.
- Average metered fare: $9.70 for trips up to 2 miles, compared with $62.71 for trips over 10 miles.

![Verified MongoDB analytics](figures/taxi_dashboard.png)

## References

- [TLC data dictionary](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf)
- [PyMongo aggregation](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/aggregation/)
- [PyMongo bulk writes](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/crud/bulk-write/)
