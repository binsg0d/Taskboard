export class ApiError extends Error {
  constructor(status, message, errors = []) {
    super(message);
    this.status = status;
    this.errors = errors;
  }
}

async function request(path, options = {}) {
  const response = await fetch(path, options);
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

export async function fetchProjects() {
  const response = await request("/projects");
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
