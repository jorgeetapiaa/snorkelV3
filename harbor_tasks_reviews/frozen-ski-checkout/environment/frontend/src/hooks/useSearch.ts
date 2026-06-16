import { useState, useCallback } from 'react';

export function useSearch(debounceMs = 300) {
  const [query, setQuery] = useState('');
  const [debouncedQuery, setDebouncedQuery] = useState('');
  const [timerId, setTimerId] = useState<ReturnType<typeof setTimeout> | null>(null);

  const updateQuery = useCallback((value: string) => {
    setQuery(value);
    if (timerId) clearTimeout(timerId);
    const id = setTimeout(() => setDebouncedQuery(value), debounceMs);
    setTimerId(id);
  }, [debounceMs, timerId]);

  const clear = useCallback(() => { setQuery(''); setDebouncedQuery(''); }, []);

  return { query, debouncedQuery, updateQuery, clear };
}
