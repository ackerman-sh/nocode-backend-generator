import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Folder, Plus, LogOut, Trash2, RotateCcw, Flame } from 'lucide-react';

import api, { getErrorMessage, getResponseData, setStoredCsrfToken } from '../api';


export default function Dashboard() {
  const [activeProjects, setActiveProjects] = useState([]);
  const [trashProjects, setTrashProjects] = useState([]);
  const [newProjectName, setNewProjectName] = useState('');
  const [frameworkChoice, setFrameworkChoice] = useState('flask');
  const [activeTab, setActiveTab] = useState('active');
  const [statusInfo, setStatusInfo] = useState({ tone: 'info', message: '' });
  const navigate = useNavigate();

  const setStatus = (tone, message) => {
    setStatusInfo({ tone, message });
  };

  const loadProjects = async () => {
    try {
      const [activeRes, trashRes] = await Promise.all([
        api.post('/projects/list'),
        api.post('/projects/trash/list'),
      ]);
      setActiveProjects(getResponseData(activeRes).projects || []);
      setTrashProjects(getResponseData(trashRes).projects || []);
    } catch (error) {
      if (error.response?.status === 401) {
        navigate('/auth');
        return;
      }
      setStatus('error', getErrorMessage(error, 'Failed to load projects'));
    }
  };

  useEffect(() => {
    loadProjects();
  }, []);

  const handleCreateProject = async (event) => {
    event.preventDefault();
    if (!newProjectName.trim()) {
      setStatus('warning', 'Project name is required.');
      return;
    }

    try {
      const res = await api.post('/projects/create', {
        name: newProjectName.trim(),
        framework_language: 'python',
        framework_choice: frameworkChoice,
      });
      const data = getResponseData(res);
      setNewProjectName('');
      setStatus('success', `Created ${frameworkChoice} project successfully.`);
      await loadProjects();
      navigate(`/project/${data.project_id}`);
    } catch (error) {
      setStatus('error', getErrorMessage(error, 'Failed to create project'));
    }
  };

  const handleMoveToTrash = async (projectId) => {
    try {
      await api.post('/projects/trash', { project_id: projectId });
      setStatus('success', 'Project moved to trash.');
      await loadProjects();
    } catch (error) {
      setStatus('error', getErrorMessage(error, 'Failed to move project to trash'));
    }
  };

  const handleRestore = async (projectId) => {
    try {
      await api.post('/projects/restore', { project_id: projectId });
      setStatus('success', 'Project restored.');
      await loadProjects();
    } catch (error) {
      setStatus('error', getErrorMessage(error, 'Failed to restore project'));
    }
  };

  const handlePurge = async (projectId) => {
    try {
      await api.delete(`/projects/purge/${projectId}`);
      setStatus('success', 'Project purged permanently.');
      await loadProjects();
    } catch (error) {
      setStatus('error', getErrorMessage(error, 'Failed to purge project'));
    }
  };

  const handleLogout = async () => {
    try {
      await api.post('/auth/logout');
      setStoredCsrfToken(null);
      navigate('/');
    } catch (_error) {
      setStatus('error', 'Logout failed.');
    }
  };

  const statusToneClasses = {
    success: 'border-emerald-200 bg-emerald-50 text-emerald-700',
    warning: 'border-amber-200 bg-amber-50 text-amber-700',
    error: 'border-red-200 bg-red-50 text-red-700',
    info: 'border-blue-200 bg-blue-50 text-blue-700',
  };

  const displayedProjects = activeTab === 'active' ? activeProjects : trashProjects;

  return (
    <div className="min-h-screen bg-gray-50 flex">
      <div className="w-72 bg-gray-900 text-white flex flex-col">
        <div className="p-6 text-xl font-bold border-b border-gray-800 tracking-wider">
          Workspace
        </div>
        <div className="p-4 flex-grow space-y-2">
          <button
            type="button"
            onClick={() => setActiveTab('active')}
            className={`flex items-center justify-between w-full p-3 rounded-lg transition ${
              activeTab === 'active'
                ? 'bg-gray-800 text-white'
                : 'text-gray-300 hover:text-white hover:bg-gray-800/70'
            }`}
          >
            <span className="flex items-center gap-3">
              <Folder size={18} />
              Active Projects
            </span>
            <span className="text-xs font-semibold">{activeProjects.length}</span>
          </button>

          <button
            type="button"
            onClick={() => setActiveTab('trash')}
            className={`flex items-center justify-between w-full p-3 rounded-lg transition ${
              activeTab === 'trash'
                ? 'bg-gray-800 text-white'
                : 'text-gray-300 hover:text-white hover:bg-gray-800/70'
            }`}
          >
            <span className="flex items-center gap-3">
              <Trash2 size={18} />
              Trash
            </span>
            <span className="text-xs font-semibold">{trashProjects.length}</span>
          </button>
        </div>

        <div className="p-4 border-t border-gray-800">
          <button onClick={handleLogout} className="flex items-center space-x-3 text-red-400 hover:text-red-300 w-full p-2">
            <LogOut size={18} /> <span>Logout</span>
          </button>
        </div>
      </div>

      <div className="flex-grow p-10">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h2 className="text-3xl font-bold text-gray-800">
              {activeTab === 'active' ? 'Active Projects' : 'Trash'}
            </h2>
            <p className="text-sm text-gray-500 mt-2">
              {activeTab === 'active'
                ? 'Create and manage Python workspace engines.'
                : 'Restore projects or purge them permanently.'}
            </p>
          </div>
        </div>

        <div className={`rounded-xl border px-4 py-3 text-sm font-medium mb-8 ${statusToneClasses[statusInfo.tone]}`}>
          {statusInfo.message || 'Workspace ready.'}
        </div>

        <form onSubmit={handleCreateProject} className="flex space-x-4 mb-10 bg-white p-6 rounded-xl shadow-sm border border-gray-200">
          <input
            type="text"
            placeholder="New Project Name..."
            className="flex-grow border border-gray-300 rounded-lg p-3 focus:outline-none focus:ring-2 focus:ring-blue-500"
            value={newProjectName}
            onChange={(event) => setNewProjectName(event.target.value)}
          />
          <select
            className="border border-gray-300 rounded-lg p-3 bg-white text-gray-700"
            value={frameworkChoice}
            onChange={(event) => setFrameworkChoice(event.target.value)}
          >
            <option value="flask">Flask</option>
            <option value="fastapi">FastAPI</option>
          </select>
          <button
            type="submit"
            className="bg-blue-600 hover:bg-blue-700 text-white px-6 py-3 rounded-lg font-bold flex items-center shadow-md"
          >
            <Plus size={20} className="mr-2" /> Create Engine
          </button>
        </form>

        <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-6">
          {displayedProjects.length === 0 ? (
            <p className="text-gray-500 col-span-3">
              {activeTab === 'active'
                ? 'No active projects. Create one above to enter the designer.'
                : 'Trash is empty.'}
            </p>
          ) : (
            displayedProjects.map((project) => (
              <div
                key={project.id}
                onClick={() => activeTab === 'active' && navigate(`/project/${project.id}`)}
                className={`bg-white p-6 rounded-xl shadow-sm border border-gray-200 transition ${
                  activeTab === 'active'
                    ? 'hover:shadow-md hover:border-blue-400 cursor-pointer'
                    : 'hover:shadow-md'
                }`}
              >
                <div className="flex justify-between items-start mb-4 gap-3">
                  <div>
                    <h3 className="text-xl font-bold text-gray-800">{project.name}</h3>
                    <p className="text-xs text-gray-400 mt-2">ID: {project.id.split('-')[0]}...</p>
                  </div>
                  <span className="text-xs bg-gray-100 text-gray-600 px-2 py-1 rounded border border-gray-200 uppercase font-semibold">
                    {project.framework}
                  </span>
                </div>

                <p className="text-sm text-gray-500">
                  Status: <span className={project.status === 'active' ? 'text-emerald-600' : 'text-amber-600'}>{project.status}</span>
                </p>

                {project.description && (
                  <p className="text-sm text-gray-600 mt-3 line-clamp-3">{project.description}</p>
                )}

                <div className="mt-5 flex flex-wrap gap-2">
                  {activeTab === 'active' ? (
                    <>
                      <button
                        type="button"
                        onClick={(event) => {
                          event.stopPropagation();
                          navigate(`/project/${project.id}`);
                        }}
                        className="px-3 py-2 rounded-lg bg-blue-600 text-white text-sm font-semibold hover:bg-blue-500"
                      >
                        Open
                      </button>
                      <button
                        type="button"
                        onClick={(event) => {
                          event.stopPropagation();
                          handleMoveToTrash(project.id);
                        }}
                        className="px-3 py-2 rounded-lg border border-amber-200 bg-amber-50 text-amber-700 text-sm font-semibold hover:bg-amber-100 flex items-center gap-2"
                      >
                        <Trash2 size={14} />
                        Trash
                      </button>
                    </>
                  ) : (
                    <>
                      <button
                        type="button"
                        onClick={() => handleRestore(project.id)}
                        className="px-3 py-2 rounded-lg border border-emerald-200 bg-emerald-50 text-emerald-700 text-sm font-semibold hover:bg-emerald-100 flex items-center gap-2"
                      >
                        <RotateCcw size={14} />
                        Restore
                      </button>
                      <button
                        type="button"
                        onClick={() => handlePurge(project.id)}
                        className="px-3 py-2 rounded-lg border border-red-200 bg-red-50 text-red-700 text-sm font-semibold hover:bg-red-100 flex items-center gap-2"
                      >
                        <Flame size={14} />
                        Purge
                      </button>
                    </>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
