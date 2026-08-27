import math
from datetime import datetime, timedelta
from app.core.database import get_supabase

client = get_supabase()

# Delete existing seed data
client.table('commodity_prices').delete().eq('source', 'SEED_DATA').execute()

# Generate 90 days of synthetic prices mimicking the SQL
now = datetime.now()
rows = []
for gs in range(1, 91):
    if gs <= 60:
        price = 54500 + (gs * 60) + (math.sin(gs * 0.3) * 1200)
    elif gs <= 75:
        price = 58200 + ((gs - 60) * 180) + (math.sin(gs * 0.4) * 800)
    else:
        price = 62800 + ((gs - 75) * 90) + (math.sin(gs * 0.5) * 600)
    
    rows.append({
        'commodity': 'MCX_STEEL_HRC',
        'exchange': 'MCX',
        'price': price,
        'currency': 'INR',
        'price_type': 'CLOSE',
        'timestamp': (now - timedelta(days=90 - gs)).isoformat(),
        'source': 'SEED_DATA'
    })

# Insert into Supabase
client.table('commodity_prices').insert(rows).execute()

# Verify
res = client.table('commodity_prices').select('price').eq('source', 'SEED_DATA').execute()
prices = [r['price'] for r in res.data]
if prices:
    print(f"Min: {min(prices):.2f}, Max: {max(prices):.2f}, Count: {len(prices)}")
else:
    print("No seed data found!")
