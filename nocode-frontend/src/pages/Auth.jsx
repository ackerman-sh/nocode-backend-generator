import React, { useState, useEffect } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import api, {
  fetchCsrfToken,
  getErrorData,
  getErrorMessage,
  getResponseData,
  setStoredCsrfToken,
} from '../api';

export default function Auth() {
  const [isLogin, setIsLogin] = useState(true);
  const [formData, setFormData] = useState({ username: '', email: '', password: '' });
  const [error, setError] = useState('');
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTo = location.state?.from || '/dashboard';

  // Fetch CSRF token when page loads (Pre-flight)
  useEffect(() => {
    fetchCsrfToken();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    
    try {
      const endpoint = isLogin ? '/auth/login' : '/auth/register';
      const payload = isLogin 
        ? { username: formData.username, password: formData.password }
        : formData;

      const res = await api.post(endpoint, payload);
      const data = getResponseData(res);
      
      if (!isLogin) {
        // 1. Switch to Login View
        setIsLogin(true);
        setError('Registration successful! Please log in.');
        
        // 2. THE FIX: The backend killed the old token. We must fetch a fresh one for login!
        await fetchCsrfToken(); 
      } else {
        // If logged in successfully, save the authenticated token and go to dashboard
        if (data.csrf_token) {
          setStoredCsrfToken(data.csrf_token);
        }
        navigate(redirectTo, { replace: true });
      }
    } catch (err) {
      setError(getErrorMessage(err, 'Authentication failed'));
      // Token rotates on failure to prevent brute force
      const errorData = getErrorData(err);
      if (errorData?.new_csrf_token) {
        setStoredCsrfToken(errorData.new_csrf_token);
      }
    }
  };

  return (
    <div className="min-h-screen bg-gray-900 flex items-center justify-center px-4">
      <div className="max-w-md w-full bg-gray-800 rounded-xl shadow-2xl p-8 border border-gray-700">
        <h2 className="text-3xl font-bold text-white text-center mb-8">
          {isLogin ? 'Welcome Back' : 'Create Account'}
        </h2>
        
        {error && <div className="bg-emerald-500/10 border border-emerald-500 text-emerald-500 p-3 rounded mb-4 text-sm font-semibold">{error}</div>}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-gray-400 mb-1 text-sm">Username</label>
            <input 
              type="text" 
              required
              className="w-full bg-gray-900 text-white border border-gray-700 rounded p-3 focus:outline-none focus:border-blue-500"
              value={formData.username}
              onChange={(e) => setFormData({...formData, username: e.target.value})}
            />
          </div>
          
          {!isLogin && (
            <div>
              <label className="block text-gray-400 mb-1 text-sm">Email</label>
              <input 
                type="email" 
                required
                className="w-full bg-gray-900 text-white border border-gray-700 rounded p-3 focus:outline-none focus:border-blue-500"
                value={formData.email}
                onChange={(e) => setFormData({...formData, email: e.target.value})}
              />
            </div>
          )}

          <div>
            <label className="block text-gray-400 mb-1 text-sm">Password</label>
            <input 
              type="password" 
              required
              className="w-full bg-gray-900 text-white border border-gray-700 rounded p-3 focus:outline-none focus:border-blue-500"
              value={formData.password}
              onChange={(e) => setFormData({...formData, password: e.target.value})}
            />
          </div>

          <button type="submit" className="w-full bg-blue-600 hover:bg-blue-500 text-white font-bold py-3 rounded transition mt-6 cursor-pointer">
            {isLogin ? 'Sign In' : 'Register'}
          </button>
        </form>

        <p className="text-gray-400 text-center mt-6 text-sm">
          {isLogin ? "Don't have an account? " : "Already have an account? "}
          <button type="button" onClick={() => { setIsLogin(!isLogin); setError(''); }} className="text-blue-400 hover:underline cursor-pointer">
            {isLogin ? 'Sign up' : 'Log in'}
          </button>
        </p>
      </div>
    </div>
  );
}
