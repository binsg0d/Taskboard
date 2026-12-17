export class ApiError extends Error {
  constructor(status, message, errors = []) {
    super(message);
    this.status = status;
    this.errors = errors;
  }
}

let csrfToken = null;

async function request(path, options = {}) {
  const method = (options.method ?? "GET").toUpperCase();
  const headers = new Headers(options.headers);
  if (csrfToken && !["GET", "HEAD", "OPTIONS"].includes(method)) {
    headers.set("X-CSRF-Token", csrfToken);
  }
  const response = await fetch(path, { ...options, method, headers });
  if (!response.ok) {
    const problem = await response.json().catch(() => null);
    throw new ApiError(
      response.status,
      problem?.detail ?? response.statusText,
      problem?.errors ?? [],
    );
  }
  return response;
}

export function describeError(error) {
  if (error instanceof ApiError) {
    const fields = error.errors.map((item) => `${item.field}: ${item.message}`);
    return [`Serwer odrzucił żądanie (${error.status}): ${error.message}`, ...fields].join("\n");
  }
  return "Brak połączenia z API. Sprawdź, czy serwer działa.";
}

export async function fetchCurrentUser() {
  try {
    const response = await request("/auth/me");
    const user = await response.json();
    csrfToken = user.csrf_token;
    return user;
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      csrfToken = null;
      return null;
    }
    throw error;
  }
}

export async function register(account) {
  const response = await request("/auth/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(account),
  });
  return response.json();
}

export async function login(credentials) {
  const response = await request("/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(credentials),
  });
  const user = await response.json();
  csrfToken = user.csrf_token;
  return user;
}

export async function logout() {
  await request("/auth/logout", { method: "POST" });
  csrfToken = null;
}

export async function logoutAll() {
  await request("/auth/logout-all", { method: "POST" });
  csrfToken = null;
}

export async function fetchProjects() {
  const response = await request("/projects");
  return response.json();
}

export async function createProject(project) {
  const response = await request("/projects", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(project),
  });
  return response.json();
}

export async function fetchTasks(projectId) {
  const response = await request(`/tasks?project_id=${projectId}`);
  return response.json();
}

export async function createTask(task) {
  const response = await request("/tasks", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(task),
  });
  return response.json();
}

export async function updateTask(taskId, changes) {
  const response = await request(`/tasks/${taskId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(changes),
  });
  return response.json();
}

export async function deleteTask(taskId) {
  await request(`/tasks/${taskId}`, { method: "DELETE" });
}
