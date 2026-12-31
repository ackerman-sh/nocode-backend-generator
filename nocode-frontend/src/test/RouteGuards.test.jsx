import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { vi } from 'vitest';

import { ProtectedRoute, PublicOnlyRoute } from '../components/RouteGuards';


const { apiMock, mockFetchCsrfToken } = vi.hoisted(() => ({
  apiMock: {
    get: vi.fn(),
  },
  mockFetchCsrfToken: vi.fn(),
}));

vi.mock('../api', () => ({
  default: apiMock,
  fetchCsrfToken: mockFetchCsrfToken,
}));


describe('Route guards', () => {
  it('renders protected content when the session check succeeds', async () => {
    apiMock.get.mockResolvedValueOnce({ data: {} });
    mockFetchCsrfToken.mockResolvedValueOnce(undefined);

    render(
      <MemoryRouter initialEntries={['/dashboard']}>
        <Routes>
          <Route
            path="/dashboard"
            element={(
              <ProtectedRoute>
                <div>Protected workspace</div>
              </ProtectedRoute>
            )}
          />
          <Route path="/auth" element={<div>Auth page</div>} />
        </Routes>
      </MemoryRouter>
    );

    expect(screen.getByText(/checking workspace access/i)).toBeInTheDocument();
    expect(await screen.findByText('Protected workspace')).toBeInTheDocument();
    expect(mockFetchCsrfToken).toHaveBeenCalledTimes(1);
  });

  it('redirects authenticated users away from the public auth route', async () => {
    apiMock.get.mockResolvedValueOnce({ data: {} });

    render(
      <MemoryRouter initialEntries={['/auth']}>
        <Routes>
          <Route
            path="/auth"
            element={(
              <PublicOnlyRoute>
                <div>Auth page</div>
              </PublicOnlyRoute>
            )}
          />
          <Route path="/dashboard" element={<div>Dashboard page</div>} />
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Dashboard page')).toBeInTheDocument();
    });
  });
});
