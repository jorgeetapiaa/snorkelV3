#!/usr/bin/env python3
"""
Generate fixture data for funnel analytics testing.

This script creates realistic NDJSON event data with:
- Normal daily patterns
- Anomalous days (both high and low)
- Multiple users progressing through the funnel
"""

import json
import random
from datetime import datetime, timedelta


def generate_events():
    """Generate test events with normal and anomalous days."""
    events = []
    
    # Test period: 10 days
    base_date = datetime(2024, 1, 15, 0, 0, 0)
    
    # Define daily patterns
    # Days 0-2, 4-7, 9: Normal (40-50 purchases)
    # Day 3: Low anomaly (8 purchases - more than 3 sigma below mean)
    # Day 8: High anomaly (90 purchases - more than 3 sigma above mean)
    
    daily_configs = [
        {'date_offset': 0, 'purchases': 45, 'anomaly': False},   # 2024-01-15
        {'date_offset': 1, 'purchases': 48, 'anomaly': False},   # 2024-01-16
        {'date_offset': 2, 'purchases': 43, 'anomaly': False},   # 2024-01-17
        {'date_offset': 3, 'purchases': 2, 'anomaly': True},     # 2024-01-18 LOW - very extreme
        {'date_offset': 4, 'purchases': 46, 'anomaly': False},   # 2024-01-19
        {'date_offset': 5, 'purchases': 44, 'anomaly': False},   # 2024-01-20
        {'date_offset': 6, 'purchases': 47, 'anomaly': False},   # 2024-01-21
        {'date_offset': 7, 'purchases': 42, 'anomaly': False},   # 2024-01-22
        {'date_offset': 8, 'purchases': 150, 'anomaly': True},   # 2024-01-23 HIGH - very extreme
        {'date_offset': 9, 'purchases': 45, 'anomaly': False},   # 2024-01-24 (most recent)
    ]
    
    user_id = 1000
    
    for day_config in daily_configs:
        day_offset = day_config['date_offset']
        target_purchases = day_config['purchases']
        
        # Calculate other stage counts based on funnel conversion rates
        # Typical funnel: 100 visits -> 85 views -> 60 add_cart -> 50 checkout -> 45 purchase
        # Ratios: visit=100%, view=85%, add_cart=60%, checkout=50%, purchase=45%
        
        purchase_count = target_purchases
        checkout_count = int(purchase_count / 0.9)  # ~90% checkout-to-purchase
        add_cart_count = int(checkout_count / 0.83)  # ~83% cart-to-checkout
        view_count = int(add_cart_count / 0.71)      # ~71% view-to-cart
        visit_count = int(view_count / 0.85)         # ~85% visit-to-view
        
        # Generate events for this day
        for _ in range(visit_count):
            current_user = user_id
            user_id += 1
            
            # Each user starts with visit
            hour = random.randint(0, 23)
            minute = random.randint(0, 59)
            second = random.randint(0, 59)
            
            event_time = base_date + timedelta(days=day_offset, hours=hour, minutes=minute, seconds=second)
            
            events.append({
                'timestamp': event_time.strftime('%Y-%m-%dT%H:%M:%SZ'),
                'user_id': current_user,
                'event_type': 'visit'
            })
        
        # Reset for view events
        view_users = random.sample(range(user_id - visit_count, user_id), view_count)
        for uid in view_users:
            hour = random.randint(0, 23)
            minute = random.randint(0, 59)
            second = random.randint(0, 59)
            event_time = base_date + timedelta(days=day_offset, hours=hour, minutes=minute, seconds=second)
            
            events.append({
                'timestamp': event_time.strftime('%Y-%m-%dT%H:%M:%SZ'),
                'user_id': uid,
                'event_type': 'view'
            })
        
        # Add to cart
        cart_users = random.sample(view_users, min(add_cart_count, len(view_users)))
        for uid in cart_users:
            hour = random.randint(0, 23)
            minute = random.randint(0, 59)
            second = random.randint(0, 59)
            event_time = base_date + timedelta(days=day_offset, hours=hour, minutes=minute, seconds=second)
            
            events.append({
                'timestamp': event_time.strftime('%Y-%m-%dT%H:%M:%SZ'),
                'user_id': uid,
                'event_type': 'add_to_cart'
            })
        
        # Checkout
        checkout_users = random.sample(cart_users, min(checkout_count, len(cart_users)))
        for uid in checkout_users:
            hour = random.randint(0, 23)
            minute = random.randint(0, 59)
            second = random.randint(0, 59)
            event_time = base_date + timedelta(days=day_offset, hours=hour, minutes=minute, seconds=second)
            
            events.append({
                'timestamp': event_time.strftime('%Y-%m-%dT%H:%M:%SZ'),
                'user_id': uid,
                'event_type': 'checkout'
            })
        
        # Purchase
        purchase_users = random.sample(checkout_users, min(purchase_count, len(checkout_users)))
        for uid in purchase_users:
            hour = random.randint(0, 23)
            minute = random.randint(0, 59)
            second = random.randint(0, 59)
            event_time = base_date + timedelta(days=day_offset, hours=hour, minutes=minute, seconds=second)
            
            events.append({
                'timestamp': event_time.strftime('%Y-%m-%dT%H:%M:%SZ'),
                'user_id': uid,
                'event_type': 'purchase'
            })
    
    # Add some noise events (invalid event types to test filtering)
    for i in range(10):
        events.append({
            'timestamp': (base_date + timedelta(days=random.randint(0, 9))).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'user_id': 9999 + i,
            'event_type': 'page_view'  # Should be ignored
        })
    
    # Shuffle events to simulate realistic order
    random.shuffle(events)
    
    return events


if __name__ == '__main__':
    random.seed(42)  # For reproducibility
    events = generate_events()
    
    # Write to NDJSON
    with open('events.ndjson', 'w') as f:
        for event in events:
            f.write(json.dumps(event) + '\n')
    
    print(f"Generated {len(events)} events")
