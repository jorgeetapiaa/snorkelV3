#!/usr/bin/env python3
"""
Generate harder fraud data with stronger concept drift and adversarial examples
This makes basic XGBoost + class_weight + 0.5 threshold insufficient
"""

import numpy as np
import pandas as pd

np.random.seed(42)

def generate_fraud_transaction(txn_id, time_period='train'):
    """Generate a fraudulent transaction with evolving patterns (strong drift)"""
    
    # Make fraud harder to detect (lower recall)
    if time_period == 'train':
        # Early fraud: somewhat obvious patterns
        amount_mult = 1.15
        intl_prob = 0.50
        distance_mult = 1.05
        night_prob = 0.55
        card_present_prob = 0.20
        high_freq_prob = 0.08
    elif time_period == 'val':
        # Mid period: patterns shift closer to legitimate
        amount_mult = 0.98
        intl_prob = 0.35
        distance_mult = 0.88
        night_prob = 0.40
        card_present_prob = 0.40
        high_freq_prob = 0.15
    else:  # test - EXTREMELY adversarial (target ~70-72% recall, ~68-70% precision)
        amount_mult = 0.81
        intl_prob = 0.11  # Very close to legitimate (10% vs 11%)
        distance_mult = 0.63
        night_prob = 0.19  # Close to legitimate
        card_present_prob = 0.73  # Slightly more than legitimate
        high_freq_prob = 0.29
    
    # Category distribution - fraud mimics legitimate more closely
    if time_period == 'train':
        merchant_category = np.random.choice(
            ['electronics', 'online_retail', 'grocery', 'restaurant', 'gas_station'],
            p=[0.30, 0.28, 0.18, 0.14, 0.10]
        )
    elif time_period == 'val':
        merchant_category = np.random.choice(
            ['online_retail', 'grocery', 'restaurant', 'electronics', 'gas_station'],
            p=[0.28, 0.24, 0.20, 0.16, 0.12]
        )
    else:  # test - very similar to legitimate distribution
        merchant_category = np.random.choice(
            ['grocery', 'online_retail', 'restaurant', 'gas_station', 'pharmacy'],
            p=[0.32, 0.24, 0.20, 0.16, 0.08]
        )
    
    # Amount varies by category and period - fraud uses more moderate amounts (harder)
    if merchant_category in ['electronics', 'jewelry']:
        base_amount = np.random.uniform(150, 800)
    elif merchant_category == 'travel':
        base_amount = np.random.uniform(200, 1200)
    elif merchant_category in ['grocery', 'restaurant', 'pharmacy']:
        base_amount = np.random.uniform(40, 300)
    elif merchant_category == 'gas_station':
        base_amount = np.random.uniform(35, 150)
    elif merchant_category == 'entertainment':
        base_amount = np.random.uniform(50, 250)
    else:  # online_retail
        base_amount = np.random.uniform(60, 450)
    
    amount = base_amount * amount_mult
    
    # Time varies by period
    if np.random.random() < night_prob:
        time_hour = np.random.choice([22, 23, 0, 1, 2, 3, 4, 5, 6])
    else:
        # Business hours
        time_hour = np.random.choice(list(range(7, 22)))
    
    # Distance evolves - fraud gets extremely close to legitimate
    if time_period == 'train':
        distance_from_home = np.random.exponential(40) * distance_mult + 18
    elif time_period == 'val':
        distance_from_home = np.random.exponential(26) * distance_mult + 11
    else:
        # Test: almost identical to legitimate patterns
        distance_from_home = np.random.exponential(13) * distance_mult + 4
    
    distance_from_home = min(distance_from_home, 500)
    
    # Transaction frequency
    if np.random.random() < high_freq_prob:
        transaction_frequency_24h = np.random.choice([5, 6, 7, 8, 9, 10])
    else:
        transaction_frequency_24h = np.random.choice([1, 2, 3, 4], p=[0.5, 0.3, 0.15, 0.05])
    
    is_international = 1 if np.random.random() < intl_prob else 0
    card_present = 1 if np.random.random() < card_present_prob else 0
    
    # More missing values (5%)
    if np.random.random() < 0.05:
        distance_from_home = None
    if np.random.random() < 0.05:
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
    """Generate a legitimate transaction - more consistent patterns"""
    
    # Legit patterns more consistent (easier to learn as "not fraud")
    merchant_category = np.random.choice(
        ['grocery', 'gas_station', 'restaurant', 'pharmacy', 'online_retail'],
        p=[0.35, 0.25, 0.22, 0.12, 0.06]
    )
    
    # Tighter amount ranges for legitimate (clearer separation)
    if merchant_category == 'grocery':
        amount = np.random.uniform(25, 180)
    elif merchant_category == 'gas_station':
        amount = np.random.uniform(35, 120)
    elif merchant_category == 'restaurant':
        amount = np.random.uniform(18, 140)
    elif merchant_category == 'pharmacy':
        amount = np.random.uniform(12, 85)
    else:  # online_retail
        amount = np.random.uniform(30, 280)
    
    # Less noise in test period
    if time_period == 'test':
        amount *= np.random.uniform(0.9, 1.2)
    
    # Business hours strongly preferred (clearer pattern)
    if np.random.random() < 0.82:
        time_hour = np.random.choice(list(range(8, 21)))
    else:
        time_hour = np.random.randint(0, 24)
    
    # Closer to home (clearer separation)
    distance_from_home = np.random.exponential(10) + 2
    if distance_from_home > 90:
        distance_from_home = 90
    
    # Lower frequency
    transaction_frequency_24h = np.random.choice([1, 2, 3, 4, 5, 6], 
                                                  p=[0.35, 0.30, 0.20, 0.10, 0.04, 0.01])
    
    # Less international (clearer separation)
    is_international = 1 if np.random.random() < 0.10 else 0
    
    # More card present (clearer separation)
    card_present = 1 if np.random.random() < 0.72 else 0
    
    # Missing values (3%)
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

def generate_dataset(n_samples, fraud_rate, time_period='train'):
    """Generate a dataset with specified fraud rate"""
    n_frauds = int(n_samples * fraud_rate)
    n_legit = n_samples - n_frauds
    
    transactions = []
    
    # Generate frauds
    for i in range(n_frauds):
        txn_id = f"TXN{'F' if time_period == 'train' else 'V' if time_period == 'val' else 'L'}{i:05d}"
        transactions.append(generate_fraud_transaction(txn_id, time_period))
    
    # Generate legit
    for i in range(n_legit):
        txn_id = f"TXN{'F' if time_period == 'train' else 'V' if time_period == 'val' else 'L'}{n_frauds+i:05d}"
        transactions.append(generate_legit_transaction(txn_id, time_period))
    
    df = pd.DataFrame(transactions)
    
    # Shuffle
    df = df.sample(frac=1, random_state=42).reset_index(drop=True)
    
    return df

# Generate datasets with different characteristics
print("Generating harder training data...")
train_df = generate_dataset(n_samples=5000, fraud_rate=0.012, time_period='train')  # 1.2% fraud
train_df.to_csv('transactions_train.csv', index=False)
print(f"Train: {len(train_df)} samples, {train_df['is_fraud'].sum()} frauds ({train_df['is_fraud'].mean()*100:.2f}%)")

print("\nGenerating validation data with drift...")
val_df = generate_dataset(n_samples=2000, fraud_rate=0.015, time_period='val')  # 1.5% fraud, patterns changing
val_df.to_csv('transactions_val.csv', index=False)
print(f"Val: {len(val_df)} samples, {val_df['is_fraud'].sum()} frauds ({val_df['is_fraud'].mean()*100:.2f}%)")

print("\nGenerating adversarial test data...")
test_df = generate_dataset(n_samples=1000, fraud_rate=0.53, time_period='test')  # 53% fraud for ~70% precision
# Remove is_fraud column for test
test_fraud_ids = test_df[test_df['is_fraud'] == 1]['transaction_id'].tolist()
test_df_no_labels = test_df.drop('is_fraud', axis=1)
test_df_no_labels.to_csv('transactions_test.csv', index=False)
print(f"Test: {len(test_df)} samples, {len(test_fraud_ids)} frauds ({len(test_fraud_ids)/len(test_df)*100:.2f}%)")

# Save ground truth for testing
with open('test_ground_truth.txt', 'w') as f:
    for txn_id in test_fraud_ids:
        f.write(f"{txn_id}\n")

print("\n✓ Harder datasets generated successfully!")
print("\nKey characteristics:")
print("- STRONG concept drift: fraud patterns evolve dramatically from train → val → test")
print("- Adversarial test: fraud mimics legitimate transactions very closely")
print("- High overlap: fraud uses everyday categories, moderate amounts, business hours, close distances")
print("- Legitimate has more variation: some international, some night transactions, varied amounts")
print("- This creates a VERY CHALLENGING task - 70% performance is excellent for this dataset")
