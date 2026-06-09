import numpy as np
import pandas as pd
import pickle
import os
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split

# Define mappings for categorical values
CROP_MAP = {'Paddy': 0, 'Ragi': 1, 'Onion': 2, 'Tomato': 3, 'Maize': 4, 'Groundnut': 5}
STATE_MAP = {'Karnataka': 0, 'Maharashtra': 1, 'Punjab': 2, 'Telangana': 3, 'Tamil Nadu': 4}

# Weather / Crop patterns to generate realistic synthetic data
# base_price (per quintal in INR), rainfall_pref, temp_pref, humidity_pref
CROP_PROFILES = {
    'Paddy': {'base_price': 2200, 'rainfall': (150, 250), 'temp': (22, 32), 'humidity': (70, 90)},
    'Ragi': {'base_price': 3800, 'rainfall': (50, 100), 'temp': (20, 30), 'humidity': (50, 70)},
    'Onion': {'base_price': 1800, 'rainfall': (70, 120), 'temp': (15, 35), 'humidity': (60, 80)},
    'Tomato': {'base_price': 1500, 'rainfall': (60, 110), 'temp': (18, 30), 'humidity': (60, 75)},
    'Maize': {'base_price': 2000, 'rainfall': (80, 150), 'temp': (22, 30), 'humidity': (65, 80)},
    'Groundnut': {'base_price': 5500, 'rainfall': (100, 160), 'temp': (25, 34), 'humidity': (65, 85)}
}

STATE_PROFILES = {
    'Karnataka': {'price_mult': 1.0, 'temp_offset': 0},
    'Maharashtra': {'price_mult': 1.05, 'temp_offset': 1},
    'Punjab': {'price_mult': 1.15, 'temp_offset': -2},
    'Telangana': {'price_mult': 0.98, 'temp_offset': 2},
    'Tamil Nadu': {'price_mult': 1.02, 'temp_offset': 3}
}

def generate_synthetic_data(num_samples=8000):
    np.random.seed(42)
    data = []
    
    crops = list(CROP_PROFILES.keys())
    states = list(STATE_PROFILES.keys())
    
    for _ in range(num_samples):
        crop = np.random.choice(crops)
        state = np.random.choice(states)
        month = np.random.randint(1, 13)
        
        # Get baseline features
        crop_prof = CROP_PROFILES[crop]
        state_prof = STATE_PROFILES[state]
        
        # Weather generation based on crop profile with noise
        rainfall = np.random.normal(
            loc=np.mean(crop_prof['rainfall']), 
            scale=(crop_prof['rainfall'][1] - crop_prof['rainfall'][0]) / 4
        )
        rainfall = max(10, rainfall) # cap minimum
        
        temp = np.random.normal(
            loc=np.mean(crop_prof['temp']) + state_prof['temp_offset'],
            scale=3
        )
        
        humidity = np.random.normal(
            loc=np.mean(crop_prof['humidity']),
            scale=5
        )
        humidity = min(100, max(20, humidity))
        
        # Base historical price
        base_p = crop_prof['base_price'] * state_prof['price_mult']
        
        # Dynamic pricing formula based on supply/demand and seasonal patterns
        # Rainy season / heavy monsoon can impact vegetable (Tomato/Onion) prices upward (scarcity)
        weather_factor = 1.0
        if crop in ['Tomato', 'Onion']:
            if rainfall > crop_prof['rainfall'][1] * 1.2:
                weather_factor += 0.25 # Flood damages crop -> price spikes
            elif rainfall < crop_prof['rainfall'][0] * 0.6:
                weather_factor += 0.15 # Drought -> price spikes
        else: # grains
            if rainfall > crop_prof['rainfall'][1] * 1.2:
                weather_factor -= 0.10 # Good crop -> price decreases slightly (high supply)
            elif rainfall < crop_prof['rainfall'][0] * 0.6:
                weather_factor += 0.20 # Low rain -> price rises
                
        # Seasonal factor (month-based)
        # Festive season in Oct-Nov (months 10, 11) increases demand
        season_factor = 1.0
        if month in [10, 11]:
            season_factor += 0.10
        elif month in [3, 4]: # Harvest seasons for grains might decrease pricing
            season_factor -= 0.08
            
        # Add random economic fluctuations (-10% to +10%)
        market_fluctuation = np.random.uniform(0.9, 1.1)
        
        # Final price calculation
        market_price = base_p * weather_factor * season_factor * market_fluctuation
        market_price = round(market_price, 2)
        
        # Historical price reference for features
        hist_price = base_p * np.random.uniform(0.92, 1.08)
        hist_price = round(hist_price, 2)
        
        data.append({
            'cropName': crop,
            'state': state,
            'month': month,
            'rainfall': round(rainfall, 1),
            'temperature': round(temp, 1),
            'humidity': round(humidity, 1),
            'historicalPrices': hist_price,
            'marketPrice': market_price
        })
        
    return pd.DataFrame(data)

def train_model():
    print("Generating training dataset...")
    df = generate_synthetic_data(10000)
    
    # Encode categoricals
    df['crop_encoded'] = df['cropName'].map(CROP_MAP)
    df['state_encoded'] = df['state'].map(STATE_MAP)
    
    # Feature columns
    features = ['crop_encoded', 'state_encoded', 'month', 'rainfall', 'temperature', 'humidity', 'historicalPrices']
    target = 'marketPrice'
    
    X = df[features]
    y = df[target]
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    print(f"Training Random Forest Regressor on {len(X_train)} samples...")
    model = RandomForestRegressor(n_estimators=100, random_state=42, max_depth=12)
    model.fit(X_train, y_train)
    
    train_score = model.score(X_train, y_train)
    test_score = model.score(X_test, y_test)
    print(f"Model trained successfully. Train R2: {train_score:.4f}, Test R2: {test_score:.4f}")
    
    # Package model and mappings
    model_data = {
        'model': model,
        'crop_map': CROP_MAP,
        'state_map': STATE_MAP,
        'features': features
    }
    
    os.makedirs('models', exist_ok=True)
    model_path = os.path.join('models', 'crop_model.pkl')
    with open(model_path, 'wb') as f:
        pickle.dump(model_data, f)
        
    print(f"Serialized model saved to {model_path}")

if __name__ == "__main__":
    train_model()
