#!/usr/bin/env python3
"""
Generate easier-to-predict fraud data for Medium difficulty task
Fraud patterns are clearer but still require proper handling of imbalance and drift
"""

import numpy as np
import pandas as pd

np.random.seed(42)

def generate_fraud_transaction(txn_id, time_period='train'):
    """Generate a fraudulent transaction with clearer signals"""
    
    # Frauds have distinctive patterns:
    # - Higher amounts (especially for online/electronics)
    # - More likely international
    # - Higher distance from home
    # - Less likely to have card present
    # - Unusual hours (night/early morning)
    
    # Time period affects fraud patterns (concept drift)
    if time_period == 'train':
        amount_mult = 1.0
        intl_prob = 0.6
        distance_mult = 1.0
    elif time_period == 'val':
        amount_mult = 1.3  # Frauds getting bolder
        intl_prob = 0.7
        distance_mult = 1.2
    else:  # test - adversarial but still detectable
        amount_mult = 1.5
        intl_prob = 0.75
        distance_mult = 1.4
    
    # High-value fraud categories
    merchant_category = np.random.choice(
        ['online_retail', 'electronics', 'jewelry', 'travel'],
        p=[0.4, 0.3, 0.2, 0.1]
    )
    
    # Higher amounts
    if merchant_category in ['electronics', 'jewelry']:
        amount = np.random.uniform(300, 1500) * amount_mult
    elif merchant_category == 'travel':
        amount = np.random.uniform(500, 2500) * amount_mult
    else:  # online_retail
        amount = np.random.uniform(150, 800) * amount_mult
    
    # Night hours or early morning (22-6)
    if np.random.random() < 0.7:
        time_hour = np.random.choice([22, 23, 0, 1, 2, 3, 4, 5, 6])
    else:
        time_hour = np.random.randint(0, 24)
    
    # Higher distance from home
    distance_from_home = np.random.exponential(50) * distance_mult + 20
    if distance_from_home > 500:
        distance_from_home = 500  # cap
    
    # Fewer transactions (fraudsters test cards)
    transaction_frequency_24h = np.random.choice([1, 2, 3, 4], p=[0.5, 0.3, 0.15, 0.05])
    
    # More likely international
    is_international = 1 if np.random.random() < intl_prob else 0
    
    # Less likely card present
    card_present = 1 if np.random.random() < 0.2 else 0
    
    # Random missing values (3%)
    if np.random.random() < 0.03:
        distance_from_home = None
    if np.random.random() < 0.03:
        transaction_frequency_24h = None
    
    return {
        'transaction_id': txn_id,
        'amount': round(amount, 2),
        'time_hour': time_hour,
        'merchant_category': merchant_category,
        'distance_from_home': round(distance_from_home, 1) if distance_from_home is not None else None,
        'transaction_frequency_24h': transaction_frequency_24h,
        'is_international': is_international,
        'card_present': card_present,
        'is_fraud': 1
    }

def generate_legit_transaction(txn_id, time_period='train'):
    """Generate a legitimate transaction"""
    
    # Legit transactions:
    # - Lower amounts on average
    # - Mostly domestic
    # - Lower distance from home
    # - Card present more often
    # - Normal business hours
    
    # Common categories
    merchant_category = np.random.choice(
        ['grocery', 'gas_station', 'restaurant', 'pharmacy', 'online_retail', 
         'electronics', 'entertainment', 'travel'],
        p=[0.25, 0.20, 0.20, 0.10, 0.10, 0.05, 0.05, 0.05]
    )
    
    # Normal amounts
    if merchant_category == 'grocery':
        amount = np.random.uniform(10, 200)
    elif merchant_category == 'gas_station':
        amount = np.random.uniform(20, 100)
    elif merchant_category == 'restaurant':
        amount = np.random.uniform(15, 150)
    elif merchant_category == 'pharmacy':
        amount = np.random.uniform(5, 100)
    elif merchant_category == 'online_retail':
        amount = np.random.uniform(20, 300)
    elif merchant_category == 'electronics':
        amount = np.random.uniform(50, 500)
    elif merchant_category == 'entertainment':
        amount = np.random.uniform(10, 100)
    else:  # travel
        amount = np.random.uniform(100, 800)
    
    # Normal business hours (7-22) with higher probability
    if np.random.random() < 0.8:
        time_hour = np.random.randint(7, 23)
    else:
        time_hour = np.random.randint(0, 24)
    
    # Lower distance from home
    distance_from_home = np.random.exponential(8) + 1
    if distance_from_home > 100:
        distance_from_home = np.random.uniform(1, 100)
    
    # More transactions (regular usage)
    transaction_frequency_24h = np.random.choice([1, 2, 3, 4, 5, 6, 7, 8], 
                                                  p=[0.3, 0.25, 0.2, 0.1, 0.07, 0.05, 0.02, 0.01])
    
    # Mostly domestic
    is_international = 1 if np.random.random() < 0.05 else 0
    
    # Card present more often
    card_present = 1 if np.random.random() < 0.7 else 0
    
    # Random missing values (3%)
    if np.random.random() < 0.03:
        distance_from_home = None
    if np.random.random() < 0.03:
        transaction_frequency_24h = None
    
    return {
        'transaction_id': txn_id,
        'amount': round(amount, 2),
        'time_hour': time_hour,
        'merchant_category': merchant_category,
        'distance_from_home': round(distance_from_home, 1) if distance_from_home is not None else None,
        'transaction_frequency_24h': transaction_frequency_24h,
        'is_international': is_international,
        'card_present': card_present,
        'is_fraud': 0
    }

# Generate training data (3000 samples, ~1% fraud = 30 frauds)
print("Generating training data...")
train_data = []
fraud_count = 30
legit_count = 2970

for i in range(fraud_count):
    train_data.append(generate_fraud_transaction(f'TXNE{i:05d}', 'train'))

for i in range(legit_count):
    train_data.append(generate_legit_transaction(f'TXNE{fraud_count+i:05d}', 'train'))

# Shuffle
np.random.shuffle(train_data)
train_df = pd.DataFrame(train_data)
train_df.to_csv('transactions_train.csv', index=False)
print(f"Train: {len(train_df)} transactions, {train_df['is_fraud'].sum()} frauds ({train_df['is_fraud'].mean()*100:.1f}%)")

# Generate validation data (1000 samples, ~1.5% fraud = 15 frauds, slight drift)
print("Generating validation data...")
val_data = []
fraud_count = 15
legit_count = 985

for i in range(fraud_count):
    val_data.append(generate_fraud_transaction(f'TXNV{i:05d}', 'val'))

for i in range(legit_count):
    val_data.append(generate_legit_transaction(f'TXNV{fraud_count+i:05d}', 'val'))

np.random.shuffle(val_data)
val_df = pd.DataFrame(val_data)
val_df.to_csv('transactions_val.csv', index=False)
print(f"Val: {len(val_df)} transactions, {val_df['is_fraud'].sum()} frauds ({val_df['is_fraud'].mean()*100:.1f}%)")

# Generate test data (1000 samples, ~2% fraud = 20 frauds, more drift but still predictable)
print("Generating test data...")
test_data = []
fraud_count = 20
legit_count = 980

fraud_ids = []
for i in range(fraud_count):
    txn_id = f'TXNL{i*50:05d}'  # Spread out fraud IDs
    test_data.append(generate_fraud_transaction(txn_id, 'test'))
    fraud_ids.append(txn_id)

idx = 0
for i in range(legit_count):
    # Skip indices used by frauds
    while f'TXNL{idx:05d}' in fraud_ids:
        idx += 1
    test_data.append(generate_legit_transaction(f'TXNL{idx:05d}', 'test'))
    idx += 1

# Sort by transaction_id
test_data.sort(key=lambda x: x['transaction_id'])

# Remove is_fraud label from test data
test_df = pd.DataFrame(test_data)
test_df_no_label = test_df.drop('is_fraud', axis=1)
test_df_no_label.to_csv('transactions_test.csv', index=False)
print(f"Test: {len(test_df)} transactions, {test_df['is_fraud'].sum()} frauds ({test_df['is_fraud'].mean()*100:.1f}%)")

# Save ground truth
with open('test_ground_truth.txt', 'w') as f:
    for txn_id in sorted(fraud_ids):
        f.write(f"{txn_id}\n")

print(f"\nGround truth saved: {len(fraud_ids)} fraud transaction IDs")
print(f"Fraud IDs: {sorted(fraud_ids)[:5]}...{sorted(fraud_ids)[-2:]}")
print("\nData generation complete!")
