import { spawn, spawnSync } from 'node:child_process';


const FRONTEND_URL = 'http://127.0.0.1:4173';
const BACKEND_URL = 'http://127.0.0.1:5001';
const API_URL = `${BACKEND_URL}/api`;


function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}


async function waitForUrl(url, timeoutMs = 60_000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      const response = await fetch(url);
      if (response.ok) {
        return response;
      }
    } catch (_error) {
      // Service not ready yet.
    }
    await sleep(500);
  }
  throw new Error(`Timed out waiting for ${url}`);
}


function startProcess(command, args, options = {}) {
  const child = spawn(command, args, {
    stdio: 'inherit',
    ...options,
  });

  child.on('exit', (code) => {
    if (code !== null && code !== 0) {
      console.error(`Process exited with code ${code}: ${command} ${args.join(' ')}`);
    }
  });

  return child;
}


async function shutdownProcess(child) {
  if (!child || child.killed) {
    return;
  }

  child.kill('SIGTERM');
  await Promise.race([
    new Promise((resolve) => child.once('exit', resolve)),
    sleep(5_000),
  ]);

  if (!child.killed && child.exitCode === null) {
    child.kill('SIGKILL');
  }
}


function createHttpClient() {
  let cookieHeader = '';

  async function request(path, options = {}) {
    const headers = {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    };

    if (cookieHeader) {
      headers.Cookie = cookieHeader;
    }

    const response = await fetch(`${API_URL}${path}`, {
      method: options.method || 'GET',
      headers,
      body: options.body ? JSON.stringify(options.body) : undefined,
      redirect: 'manual',
    });

    const setCookieValues = response.headers.getSetCookie?.() || [];
    if (setCookieValues.length > 0) {
      cookieHeader = setCookieValues
        .map((value) => value.split(';')[0])
        .join('; ');
    }

    const text = await response.text();
    const json = text ? JSON.parse(text) : null;
    return { response, json };
  }

  return { request };
}


function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}


async function runFlow() {
  const uniqueSuffix = Date.now();
  const username = `smoke_user_${uniqueSuffix}`;
  const email = `smoke_${uniqueSuffix}@example.com`;
  const password = 'Password123!';
  const projectName = `Smoke Flask ${uniqueSuffix}`;
  const client = createHttpClient();

  const frontendResponse = await waitForUrl(FRONTEND_URL);
  const frontendHtml = await frontendResponse.text();
  assert(frontendHtml.includes('<div id="root"></div>'), 'Frontend preview did not return the app shell.');

  const healthResponse = await waitForUrl(`${BACKEND_URL}/health`);
  const healthJson = await healthResponse.json();
  assert(healthJson.success === true, 'Backend health endpoint did not return a success envelope.');

  const tokenResult = await client.request('/auth/get_token');
  assert(tokenResult.response.status === 200, 'Failed to fetch initial CSRF token.');
  const registerToken = tokenResult.json.data.csrf_token;

  const registerResult = await client.request('/auth/register', {
    method: 'POST',
    headers: {
      'X-CSRF-Token': registerToken,
    },
    body: {
      username,
      email,
      password,
    },
  });
  assert(registerResult.response.status === 201, 'Registration failed.');

  const loginTokenResult = await client.request('/auth/get_token');
  const loginToken = loginTokenResult.json.data.csrf_token;

  const loginResult = await client.request('/auth/login', {
    method: 'POST',
    headers: {
      'X-CSRF-Token': loginToken,
    },
    body: {
      username,
      password,
    },
  });
  assert(loginResult.response.status === 200, 'Login failed.');
  const authToken = loginResult.json.data.csrf_token;

  const createProjectResult = await client.request('/projects/create', {
    method: 'POST',
    headers: {
      'X-CSRF-Token': authToken,
    },
    body: {
      name: projectName,
      framework_language: 'python',
      framework_choice: 'flask',
    },
  });
  assert(createProjectResult.response.status === 201, 'Project creation failed.');
  const projectId = createProjectResult.json.data.project_id;

  const architectureResult = await client.request(`/architecture/${projectId}`);
  assert(architectureResult.response.status === 200, 'Architecture load failed.');

  const saveArchitectureResult = await client.request('/architecture/save', {
    method: 'POST',
    headers: {
      'X-CSRF-Token': authToken,
    },
    body: {
      project_id: projectId,
      nodes: architectureResult.json.data.nodes,
      edges: architectureResult.json.data.edges,
    },
  });
  assert(saveArchitectureResult.response.status === 200, 'Architecture save failed.');
  assert(saveArchitectureResult.json.data.validation.is_valid, 'Starter architecture did not validate.');

  const generateResult = await client.request(`/generate/${projectId}`, {
    method: 'POST',
    headers: {
      'X-CSRF-Token': authToken,
    },
  });
  assert(generateResult.response.status === 200, 'Generation failed.');
  assert(generateResult.json.data.details.status === 'prepared', 'Generation did not prepare artifacts as expected.');

  const historyResult = await client.request(`/generate/history/${projectId}`);
  assert(historyResult.response.status === 200, 'Generation history failed.');
  assert(historyResult.json.data.count === 1, 'Generation history did not record the run.');

  console.log('HTTP smoke flow passed.');
}


async function main() {
  const frontendEnv = {
    ...process.env,
    VITE_API_BASE_URL: API_URL,
  };

  const buildResult = spawnSync('npm', ['run', 'build'], {
    stdio: 'inherit',
    env: frontendEnv,
  });
  if (buildResult.status !== 0) {
    throw new Error(`Frontend build failed with status ${buildResult.status}`);
  }

  const backendProcess = startProcess('../backend/env/bin/python', ['../backend/scripts/run_e2e_server.py']);
  const frontendProcess = startProcess('npm', ['run', 'preview', '--', '--host', '127.0.0.1', '--port', '4173'], {
    env: frontendEnv,
  });

  try {
    await runFlow();
  } finally {
    await shutdownProcess(frontendProcess);
    await shutdownProcess(backendProcess);
  }
}


main().catch((error) => {
  console.error(error);
  process.exit(1);
});
