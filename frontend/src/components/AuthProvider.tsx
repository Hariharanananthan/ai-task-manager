import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import {
  clearAllConversationStorage,
  getAuthToken,
  getStoredUser,
  login,
  logout,
  setAuthToken,
  setStoredUser,
} from '../api/client';
import type { AuthState, LoginCredentials, User } from '../types';

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const storedToken = getAuthToken();
    const storedUser = getStoredUser();
    if (storedToken && storedUser) {
      setToken(storedToken);
      setUser(storedUser);
    }
    setLoading(false);
  }, []);

  const handleLogin = async (credentials: LoginCredentials) => {
    const response = await login(credentials);
    setToken(response.token);
    setUser(response.user);
    setAuthToken(response.token);
    setStoredUser(response.user);
  };

  const handleLogout = async () => {
    try {
      await logout();
    } catch {
      // ignore logout errors; clear local state anyway
    }
    setToken(null);
    setUser(null);
    setAuthToken(null);
    setStoredUser(null);
    clearAllConversationStorage();
  };

  const isAdmin = user?.user_role === 'admin';
  const isEmployee = user?.user_role === 'employee';

  const value: AuthState = {
    isAuthenticated: !!token,
    user,
    token,
    login: handleLogin,
    logout: handleLogout,
    setAuth: (t, u) => {
      setToken(t);
      setUser(u);
      setAuthToken(t);
      setStoredUser(u);
    },
    isAdmin,
    isEmployee,
  };

  if (loading) {
    return null;
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
