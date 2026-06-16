import { useState, useCallback } from 'react';

interface AuthState { userId: string | null; token: string | null; loading: boolean }

export function useAuth() {
  const [state, setState] = useState<AuthState>({ userId: null, token: null, loading: false });

  const login = useCallback(async (email: string, password: string) => {
    setState((s) => ({ ...s, loading: true }));
    setState({ userId: `user_${email.split('@')[0]}`, token: 'tok_' + Date.now(), loading: false });
  }, []);

  const logout = useCallback(() => setState({ userId: null, token: null, loading: false }), []);

  return { ...state, login, logout, isAuthenticated: !!state.token };
}
