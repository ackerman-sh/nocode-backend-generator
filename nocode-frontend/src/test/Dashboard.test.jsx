import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { vi } from 'vitest';

import Dashboard from '../pages/Dashboard';
import { successResponse } from './apiTestUtils';


const { mockNavigate, apiMock, mockSetStoredCsrfToken } = vi.hoisted(() => ({
  mockNavigate: vi.fn(),
  apiMock: {
    get: vi.fn(),
    post: vi.fn(),
    delete: vi.fn(),
  },
  mockSetStoredCsrfToken: vi.fn(),
}));


vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom');
  return {
    ...actual,
    useNavigate: () => mockNavigate,
  };
});


vi.mock('../api', () => ({
  default: apiMock,
  getResponseData: (response) => response?.data?.data ?? {},
  getErrorMessage: (error, fallback = 'Request failed') =>
    error?.response?.data?.error?.message || error?.message || fallback,
  setStoredCsrfToken: mockSetStoredCsrfToken,
}));


describe('Dashboard page', () => {
  it('loads projects and creates a new python project', async () => {
    apiMock.post.mockImplementation((url, payload) => {
      if (url === '/projects/list') {
        return Promise.resolve(successResponse({
          count: 1,
          projects: [
            {
              id: 'project-1',
              name: 'Existing API',
              framework: 'flask',
              status: 'active',
              description: 'Existing project',
            },
          ],
        }));
      }

      if (url === '/projects/trash/list') {
        return Promise.resolve(successResponse({ count: 0, projects: [] }));
      }

      if (url === '/projects/create') {
        return Promise.resolve(successResponse({ project_id: 'project-2' }));
      }

      throw new Error(`Unhandled dashboard API call: ${url} ${JSON.stringify(payload)}`);
    });

    render(<Dashboard />);

    expect(await screen.findByText('Existing API')).toBeInTheDocument();

    fireEvent.change(screen.getByPlaceholderText(/new project name/i), {
      target: { value: 'Generated API' },
    });
    fireEvent.change(screen.getByRole('combobox'), {
      target: { value: 'fastapi' },
    });
    fireEvent.click(screen.getByRole('button', { name: /create engine/i }));

    await waitFor(() => {
      expect(apiMock.post).toHaveBeenCalledWith('/projects/create', {
        name: 'Generated API',
        framework_language: 'python',
        framework_choice: 'fastapi',
      });
      expect(mockNavigate).toHaveBeenCalledWith('/project/project-2');
    });

    expect(screen.getByText(/created fastapi project successfully/i)).toBeInTheDocument();
  }, 15000);
});
