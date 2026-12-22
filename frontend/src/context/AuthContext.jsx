import { createContext, useContext, useState, useEffect } from 'react';
import axiosClient from '../api/axiosClient';
import { flushOfflineQueue } from '../offline/offlineQueue';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const saved = localStorage.getItem('user');
    return saved ? JSON.parse(saved) : null;
  });
  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [syncBanner, setSyncBanner] = useState('');

  const refreshProfile = async () => {
    try {
      const res = await axiosClient.get('/users/me/');
      setUser(res.data);
      localStorage.setItem('user', JSON.stringify(res.data));
    } catch {
      // Ignore if unauthenticated
    }
  };

  useEffect(() => {
    if (localStorage.getItem('access_token')) {
      refreshProfile();
    }

    const handleOnline = async () => {
      setIsOnline(true);
      const count = await flushOfflineQueue(axiosClient);
      if (count > 0) {
        setSyncBanner(`Back online! Synced ${count} offline order(s) automatically.`);
        setTimeout(() => setSyncBanner(''), 5000);
      }
    };

    const handleOffline = () => setIsOnline(false);

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);
    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);

  const login = async (email, password) => {
    const res = await axiosClient.post('/users/login/', { email, password });
    localStorage.setItem('access_token', res.data.access);
    localStorage.setItem('refresh_token', res.data.refresh);
    localStorage.setItem('user', JSON.stringify(res.data.user));
    setUser(res.data.user);
    return res.data.user;
  };

  const logout = () => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    localStorage.removeItem('user');
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{ user, setUser, login, logout, refreshProfile, isOnline, syncBanner }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
