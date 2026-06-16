import React, { useState, useEffect } from 'react';
import { api } from '../api/client.js';

interface ProfilePageProps {
  customerId: string;
}

export function ProfilePage({ customerId }: ProfilePageProps) {
  const [customer, setCustomer] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.customers.get(customerId)
      .then(setCustomer)
      .finally(() => setLoading(false));
  }, [customerId]);

  if (loading) return <div data-testid="loading">Loading...</div>;
  if (!customer) return <div data-testid="not-found">Customer not found</div>;

  return (
    <div data-testid="profile-page" className="profile-page">
      <h2>{customer.name}</h2>
      <p data-testid="loyalty-tier">Tier: <span className={`tier-${customer.loyaltyTier}`}>{customer.loyaltyTier}</span></p>
      <p data-testid="member-status">{customer.isMember ? '⭐ Member' : 'Standard'}</p>
    </div>
  );
}
