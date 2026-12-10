"""Run locally to save credentials without echoing them or putting them in shell history."""
from pathlib import Path
from urllib.parse import quote_plus
import getpass
import os

root=Path(__file__).resolve().parents[1]
print('MongoDB Atlas database connection setup')
print('Use your DATABASE user credentials, not your MongoDB website login.')
print('Credentials stay in the local .env file, which is excluded from Git.')
host=input('Atlas hostname (for example cluster0.example.mongodb.net): ').strip()
if not host.endswith('.mongodb.net') or any(c in host for c in '/:@ '):
    raise SystemExit('Enter an Atlas hostname without a URI scheme or credentials.')
username=input('Database username: ').strip()
password=getpass.getpass('Database password (hidden): ')
if not username or not password:
    raise SystemExit('Username and password cannot be empty; no file saved.')
uri=f'mongodb+srv://{quote_plus(username)}:{quote_plus(password)}@{host}/?retryWrites=true&w=majority'
path=root/'.env'
fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
os.fchmod(fd,0o600)
with os.fdopen(fd,'w') as f:
    f.write(f'MONGODB_URI={uri}\nMONGODB_DATABASE=nyc_taxi_final_2025\n')
print('Saved locally. Return to the chat and say: configured.')
input('Press Enter to close this window.')
