// src/App.jsx
import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Landing from './pages/Landing';
import Auth from './pages/Auth';
import Dashboard from './pages/Dashboard';
import WorkspacePreview from './pages/WorkspacePreview';
import Canvas from './Canvas';
import { ProtectedRoute, PublicOnlyRoute } from './components/RouteGuards';

function App() {
  return (
    <Router>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route
          path="/auth"
          element={(
            <PublicOnlyRoute>
              <Auth />
            </PublicOnlyRoute>
          )}
        />
        <Route
          path="/dashboard"
          element={(
            <ProtectedRoute>
              <Dashboard />
            </ProtectedRoute>
          )}
        />
        <Route
          path="/project/:projectId"
          element={(
            <ProtectedRoute>
              <Canvas />
            </ProtectedRoute>
          )}
        />
        <Route
          path="/project/:projectId/preview"
          element={(
            <ProtectedRoute>
              <WorkspacePreview />
            </ProtectedRoute>
          )}
        />
      </Routes>
    </Router>
  );
}

export default App;
