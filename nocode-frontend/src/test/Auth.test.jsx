import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { vi } from 'vitest';

import Auth from '../pages/Auth';
import { errorResponse, successResponse } from './apiTestUtils';

const expectedTokenKey = `csrf_token:${window.location.protocol}//${window.location.hostname}:5000/api`;

const { mockNavigate, mockFetchCsrfToken, apiMock } = vi.hoisted(() => ({
  mockNavigate: vi.fn(),
  mockFetchCsrfToken: vi.fn(),
  apiMock: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));


vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom');
  return {
    ...actual,
    useNavigate: () => mockNavigate,
    useLocation: () => ({
      pathname: '/auth',
      state: { from: '/project/demo-project' },
    }),
  };
});


vi.mock('../api', () => ({
  default: apiMock,
  fetchCsrfToken: mockFetchCsrfToken,
  getResponseData: (response) => response?.data?.data ?? {},
  getErrorData: (error) => error?.response?.data?.data ?? null,
  getErrorMessage: (error, fallback = 'Request failed') =>
    error?.response?.data?.error?.message || error?.message || fallback,
  setStoredCsrfToken: (token) => {
    if (token) {
      sessionStorage.setItem(expectedTokenKey, token);
    } else {
      sessionStorage.removeItem(expectedTokenKey);
    }
  },
}));


describe('Auth page', () => {
  it('logs in successfully and stores the rotated csrf token', async () => {
    apiMock.post.mockResolvedValueOnce(successResponse({
      user: { id: 'user-1', username: 'tester', role: 'user' },
      csrf_token: 'auth-token-123',
    }));

    const { container } = render(<Auth />);

    expect(mockFetchCsrfToken).toHaveBeenCalledTimes(1);

    fireEvent.change(container.querySelector('input[type="text"]'), {
      target: { value: 'tester' },
    });
    fireEvent.change(container.querySelector('input[type="password"]'), {
      target: { value: 'password123' },
    });
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }));

    await waitFor(() => {
      expect(apiMock.post).toHaveBeenCalledWith('/auth/login', {
        username: 'tester',
        password: 'password123',
      });
      expect(mockNavigate).toHaveBeenCalledWith('/project/demo-project', { replace: true });
    });

    expect(sessionStorage.getItem(expectedTokenKey)).toBe('auth-token-123');
  });

  it('shows the structured backend error and stores the fresh csrf token on login failure', async () => {
    apiMock.post.mockRejectedValueOnce(errorResponse('Invalid credentials', {
      status: 401,
      code: 'invalid_credentials',
      data: { new_csrf_token: 'fresh-token-456' },
    }));

    const { container } = render(<Auth />);

    fireEvent.change(container.querySelector('input[type="text"]'), {
      target: { value: 'tester' },
    });
    fireEvent.change(container.querySelector('input[type="password"]'), {
      target: { value: 'wrong-password' },
    });
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }));

    await waitFor(() => {
      expect(screen.getByText('Invalid credentials')).toBeInTheDocument();
    });

    expect(sessionStorage.getItem(expectedTokenKey)).toBe('fresh-token-456');
    expect(mockNavigate).not.toHaveBeenCalled();
  });
});
