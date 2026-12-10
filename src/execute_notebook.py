from pathlib import Path
import nbformat
from nbclient import NotebookClient
ROOT=Path(__file__).resolve().parents[1]
path=ROOT/'notebooks/nyc_taxi_final.ipynb'
nb=nbformat.read(path,as_version=4)
NotebookClient(nb,timeout=600,kernel_name='python3',resources={'metadata':{'path':str(ROOT)}}).execute()
nbformat.write(nb,path)
print('All notebook cells executed and saved successfully.')
