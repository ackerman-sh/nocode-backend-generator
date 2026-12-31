import React, { useEffect, useState } from 'react';
import { Navigate, useLocation } from 'react-router-dom';

import api, { fetchCsrfToken } from '../api';


function GuardFallback({ message = 'Checking session...' }) {
  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 text-gray-600">
      <div className="rounded-xl border border-gray-200 bg-white px-6 py-4 shadow-sm text-sm font-medium">
        {message}
      </div>
    </div>
  );
}


export function ProtectedRoute({ children }) {
  const [state, setState] = useState('checking');
  const location = useLocation();

  useEffect(() => {
    let isMounted = true;

    const checkSession = async () => {
      try {
        await api.get('/auth/me');
        await fetchCsrfToken();
        if (isMounted) {
          setState('authenticated');
        }
      } catch (_error) {
        if (isMounted) {
          setState('unauthenticated');
        }
      }
    };

    checkSession();

    return () => {
      isMounted = false;
    };
  }, [location.pathname]);

  if (state === 'checking') {
    return <GuardFallback message="Checking workspace access..." />;
  }

  if (state === 'unauthenticated') {
    return <Navigate to="/auth" replace state={{ from: location.pathname }} />;
  }

  return children;
}


export function PublicOnlyRoute({ children }) {
  const [state, setState] = useState('checking');
  const location = useLocation();

  useEffect(() => {
    let isMounted = true;

    const checkSession = async () => {
      try {
        await api.get('/auth/me');
        if (isMounted) {
          setState('authenticated');
        }
      } catch (_error) {
        if (isMounted) {
          setState('unauthenticated');
        }
      }
    };

    checkSession();

    return () => {
      isMounted = false;
    };
  }, [location.pathname]);

  if (state === 'checking') {
    return <GuardFallback message="Checking session..." />;
  }

  if (state === 'authenticated') {
    return <Navigate to="/dashboard" replace />;
  }

  return children;
}
