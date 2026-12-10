"""MongoDB storage and native aggregation; never prints connection credentials."""
import os
from pathlib import Path
import json
import pandas as pd
from dotenv import load_dotenv
from pymongo import MongoClient, ReplaceOne, InsertOne
from bson import BSON
ROOT = Path(__file__).resolve().parents[1]

PIPELINES = {
 'hourly': [{'$group': {'_id':'$pickup_hour','trips':{'$sum':1},'average_total':{'$avg':'$total_amount'},'average_duration':{'$avg':'$duration_minutes'}}},{'$sort':{'_id':1}}],
 'pickup_zones': [{'$group': {'_id':'$PULocationID','trips':{'$sum':1},'average_total':{'$avg':'$total_amount'}}},{'$sort':{'trips':-1,'_id':1}}],
 'daily': [{'$group': {'_id':'$pickup_date','trips':{'$sum':1},'total_charges':{'$sum':'$total_amount'}}},{'$sort':{'_id':1}}],
 'distance_bands': [{'$set':{'distance_band':{'$switch':{'branches':[
     {'case':{'$lte':['$trip_distance',2]},'then':'1: 0-2 miles'},
     {'case':{'$lte':['$trip_distance',5]},'then':'2: 2-5 miles'},
     {'case':{'$lte':['$trip_distance',10]},'then':'3: 5-10 miles'}], 'default':'4: >10 miles'}}}},
     {'$group':{'_id':'$distance_band','trips':{'$sum':1},'average_fare':{'$avg':'$fare_amount'},'average_duration':{'$avg':'$duration_minutes'}}},{'$sort':{'_id':1}}]
}

def connect():
    load_dotenv(ROOT/'.env')
    client=MongoClient(os.getenv('MONGODB_URI','mongodb://localhost:27017/'),serverSelectionTimeoutMS=5000)
    try:
        client.admin.command('ping')
    except Exception:
        raise RuntimeError('MongoDB connection failed. Check service, host, port and credentials in .env.') from None
    db=client[os.getenv('MONGODB_DATABASE','nyc_taxi_final_2025')]
    return client,db

def upload(db, layer):
    data=pd.read_parquet(ROOT/f'data/processed/{layer}.parquet')
    collection=db[f'{layer}_jan2025_seed42_v1']
    for start in range(0,len(data),2000):
        batch=[]
        ids=[int(i) for i in data.iloc[start:start+2000].index]
        existing={d['_id']:d for d in collection.find({'_id':{'$in':ids}})}
        for i,row in data.iloc[start:start+2000].iterrows():
            doc={key:(None if pd.isna(value) else value.to_pydatetime() if isinstance(value,pd.Timestamp) else value)
                 for key,value in row.items()}
            doc['_id']=int(i)
            doc=BSON(BSON.encode(doc)).decode()
            if doc['_id'] not in existing:
                batch.append(InsertOne(doc))
            elif existing[doc['_id']] != doc:
                batch.append(ReplaceOne({'_id':int(i)},doc,upsert=True))
        if batch:
            collection.bulk_write(batch,ordered=False)
        if start % 20000 == 0:
            print(f'{layer}: verified {min(start+2000,len(data)):,}/{len(data):,}',flush=True)
    assert collection.count_documents({}) == len(data), 'Existing collection differs from this data version.'
    return {'collection':collection.name,'rows':collection.count_documents({}),'columns_excluding_id':len(data.columns)}

def aggregate(db):
    silver=db.silver_jan2025_seed42_v1
    silver.create_index('pickup_hour')
    silver.create_index('PULocationID')
    silver.create_index('pickup_date')
    results={}
    for name,pipeline in PIPELINES.items():
        rows=list(silver.aggregate(pipeline))
        target=db[f'gold_{name}_jan2025_seed42_v1']
        if rows:
            target.bulk_write([ReplaceOne({'_id':r['_id']},r,upsert=True) for r in rows])
        assert sum(r['trips'] for r in rows)==silver.count_documents({})
        results[name]=rows
    (ROOT/'reports/gold_results.json').write_text(json.dumps(results,indent=2))
    return results

if __name__=='__main__':
    client,db=connect()
    try:
        for layer in ('bronze','silver'):
            print(upload(db,layer))
        aggregate(db)
        print('MongoDB gold aggregations saved.')
    finally:
        client.close()
