import { useState, useCallback } from 'react';

interface Notification { id: string; message: string; type: 'info' | 'success' | 'error' }

export function useNotifications() {
  const [notifications, setNotifications] = useState<Notification[]>([]);

  const add = useCallback((message: string, type: Notification['type'] = 'info') => {
    const id = `n_${Date.now()}`;
    setNotifications((prev) => [...prev, { id, message, type }]);
    setTimeout(() => setNotifications((prev) => prev.filter((n) => n.id !== id)), 5000);
  }, []);

  const dismiss = useCallback((id: string) => setNotifications((prev) => prev.filter((n) => n.id !== id)), []);

  return { notifications, add, dismiss };
}
