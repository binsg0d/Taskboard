import { ref, watch } from "../vendor/vue.esm-browser.js";
import * as api from "./api.js";
import TaskItem from "./TaskItem.js";

export default {
  components: { TaskItem },
  setup() {
    const projects = ref([]);
    const projectId = ref(null);
    const tasks = ref([]);
    const total = ref(0);
    const loading = ref(false);
    const error = ref("");
    const title = ref("");
    const priority = ref("medium");

    async function loadProjects() {
      try {
        projects.value = await api.fetchProjects();
        projectId.value = projects.value[0]?.id ?? null;
      } catch (e) {
        error.value = api.describeError(e);
      }
    }

    async function loadTasks() {
      loading.value = true;
      try {
        const page = await api.fetchTasks(projectId.value);
        tasks.value = page.items;
        total.value = page.total;
        error.value = "";
      } catch (e) {
        error.value = api.describeError(e);
      } finally {
        loading.value = false;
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
        error.value = api.describeError(e);
      }
    }

    async function changeStatus(task, status) {
      try {
        await api.updateTask(task.id, { status });
        await loadTasks();
      } catch (e) {
        error.value = api.describeError(e);
      }
    }

    async function removeTask(task) {
      try {
        await api.deleteTask(task.id);
        await loadTasks();
      } catch (e) {
        error.value = api.describeError(e);
      }
    }

    watch(projectId, loadTasks);
    loadProjects();

    return {
      projects,
      projectId,
      tasks,
      total,
      loading,
      error,
      title,
      priority,
      addTask,
      changeStatus,
      removeTask,
    };
  },
  template: `
    <header class="app-header">
      <h1>TaskBoard</h1>
    </header>

    <main class="layout">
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
        <div class="panel-header">
          <h2>Zadania</h2>
          <select v-model="projectId" aria-label="Projekt">
            <option v-for="project in projects" :key="project.id" :value="project.id">
              {{ project.name }}
            </option>
          </select>
        </div>

        <p v-if="error" class="message message-error">{{ error }}</p>
        <p v-if="loading" class="message">Ładowanie...</p>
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
