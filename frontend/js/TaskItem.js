export default {
  props: {
    task: { type: Object, required: true },
  },
  emits: ["status-change", "remove"],
  template: `
    <li class="task" :class="{ 'task-done': task.status === 'done' }">
      <span class="task-title">{{ task.title }}</span>
      <span class="badge" :class="'badge-' + task.priority">{{ task.priority }}</span>
      <select :value="task.status" aria-label="Status" @change="$emit('status-change', $event.target.value)">
        <option value="open">open</option>
        <option value="in_progress">in_progress</option>
        <option value="done">done</option>
      </select>
      <button type="button" class="task-delete" @click="$emit('remove')">Usuń</button>
    </li>
  `,
};
