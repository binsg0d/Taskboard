import { ref, watch } from "../vendor/vue.esm-browser.js";
import * as api from "./api.js";
import LoginForm from "./LoginForm.js";
import TaskItem from "./TaskItem.js";

export default {
  components: { LoginForm, TaskItem },
  setup() {
    const user = ref(null);
    const checkingSession = ref(true);
    const projects = ref([]);
    const projectId = ref(null);
    const tasks = ref([]);
    const total = ref(0);
    const loading = ref(false);
    const error = ref("");
    const title = ref("");
    const priority = ref("medium");
    const projectName = ref("");

    function handleError(e) {
      if (e instanceof api.ApiError && e.status === 401) {
        window.location.reload();
        return;
      }
      error.value = api.describeError(e);
    }

    async function start() {
      try {
        user.value = await api.fetchCurrentUser();
      } catch (e) {
        error.value = api.describeError(e);
      } finally {
        checkingSession.value = false;
      }
      if (user.value) {
        await loadProjects();
      }
    }

    function onLoggedIn(loggedUser) {
      user.value = loggedUser;
      loadProjects();
    }

    async function logout() {
      try {
        await api.logout();
        window.location.reload();
      } catch (e) {
        handleError(e);
      }
    }

    async function logoutAll() {
      try {
        await api.logoutAll();
        window.location.reload();
      } catch (e) {
        handleError(e);
      }
    }

    async function loadProjects() {
      try {
        projects.value = await api.fetchProjects();
        projectId.value = projects.value[0]?.id ?? null;
      } catch (e) {
        handleError(e);
      }
    }

    async function loadTasks() {
      if (projectId.value === null) {
        tasks.value = [];
        total.value = 0;
        return;
      }
      loading.value = true;
      try {
        const page = await api.fetchTasks(projectId.value);
        tasks.value = page.items;
        total.value = page.total;
        error.value = "";
      } catch (e) {
        handleError(e);
      } finally {
        loading.value = false;
      }
    }

    async function addProject() {
      try {
        const project = await api.createProject({ name: projectName.value });
        projectName.value = "";
        projects.value = await api.fetchProjects();
        projectId.value = project.id;
      } catch (e) {
        handleError(e);
      }
    }

    async function addTask() {
      try {
        await api.createTask({
          project_id: projectId.value,
          title: title.value,
          priority: priority.value,
        });
        title.value = "";
        await loadTasks();
      } catch (e) {
        handleError(e);
      }
    }

    async function changeStatus(task, status) {
      try {
        await api.updateTask(task.id, { status });
        await loadTasks();
      } catch (e) {
        handleError(e);
      }
    }

    async function removeTask(task) {
      try {
        await api.deleteTask(task.id);
        await loadTasks();
      } catch (e) {
        handleError(e);
      }
    }

    watch(projectId, loadTasks);
    start();

    return {
      user,
      checkingSession,
      projects,
      projectId,
      tasks,
      total,
      loading,
      error,
      title,
      priority,
      projectName,
      onLoggedIn,
      logout,
      logoutAll,
      addProject,
      addTask,
      changeStatus,
      removeTask,
    };
  },
  template: `
    <header class="app-header">
      <h1>TaskBoard</h1>
      <div v-if="user" class="user-bar">
        <span>{{ user.name }}</span>
        <button type="button" @click="logout">Wyloguj</button>
        <button type="button" @click="logoutAll">Wyloguj wszędzie</button>
      </div>
    </header>

    <p v-if="checkingSession" class="message">Sprawdzanie sesji...</p>
    <LoginForm v-else-if="!user" @logged-in="onLoggedIn" />
    <main v-else class="layout">
      <div class="sidebar">
        <section class="panel">
          <h2>Nowe zadanie</h2>
          <form class="task-form" @submit.prevent="addTask">
            <label for="title">Tytuł</label>
            <input id="title" v-model="title" required>

            <label for="priority">Priorytet</label>
            <select id="priority" v-model="priority">
              <option value="low">low</option>
              <option value="medium">medium</option>
              <option value="high">high</option>
            </select>

            <button type="submit" :disabled="projectId === null">Dodaj</button>
          </form>
        </section>

        <section class="panel">
          <h2>Nowy projekt</h2>
          <form class="task-form" @submit.prevent="addProject">
            <label for="project-name">Nazwa</label>
            <input id="project-name" v-model="projectName" required>

            <button type="submit">Utwórz projekt</button>
          </form>
        </section>
      </div>

      <section class="panel">
        <div class="panel-header">
          <h2>Zadania</h2>
          <select v-model="projectId" aria-label="Projekt">
            <option v-for="project in projects" :key="project.id" :value="project.id">
              {{ project.name }}
            </option>
          </select>
        </div>

        <p v-if="error" class="message message-error">{{ error }}</p>
        <p v-if="projects.length === 0" class="message">Nie należysz do żadnego projektu. Utwórz projekt albo poproś właściciela o dodanie.</p>
        <p v-else-if="loading" class="message">Ładowanie...</p>
        <p v-else-if="tasks.length === 0 && !error" class="message">Brak zadań w tym projekcie.</p>
        <ul v-else class="task-list">
          <TaskItem
            v-for="task in tasks"
            :key="task.id"
            :task="task"
            @status-change="changeStatus(task, $event)"
            @remove="removeTask(task)"
          />
        </ul>
        <p class="total">Zadań w projekcie: {{ total }}</p>
      </section>
    </main>
  `,
};
