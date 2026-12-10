import { ref } from "../vendor/vue.esm-browser.js";
import * as api from "./api.js";

export default {
  emits: ["logged-in"],
  setup(props, { emit }) {
    const mode = ref("login");
    const name = ref("");
    const email = ref("");
    const password = ref("");
    const error = ref("");

    async function submit() {
      try {
        if (mode.value === "register") {
          await api.register({ name: name.value, email: email.value, password: password.value });
        }
        const user = await api.login({ email: email.value, password: password.value });
        emit("logged-in", user);
      } catch (e) {
        error.value = api.describeError(e);
      }
    }

    function switchMode() {
      mode.value = mode.value === "login" ? "register" : "login";
      error.value = "";
    }

    return { mode, name, email, password, error, submit, switchMode };
  },
  template: `
    <main class="layout layout-single">
      <section class="panel">
        <h2>{{ mode === "login" ? "Logowanie" : "Rejestracja" }}</h2>
        <form class="task-form" @submit.prevent="submit">
          <template v-if="mode === 'register'">
            <label for="name">Imię i nazwisko</label>
            <input id="name" v-model="name" autocomplete="name" required>
          </template>

          <label for="email">E-mail</label>
          <input id="email" type="email" v-model="email" autocomplete="username" required>

          <label for="password">Hasło</label>
          <input id="password" type="password" v-model="password" required
                 :autocomplete="mode === 'login' ? 'current-password' : 'new-password'">

          <button type="submit">{{ mode === "login" ? "Zaloguj" : "Załóż konto" }}</button>
        </form>
        <p v-if="error" class="message message-error">{{ error }}</p>
        <button type="button" class="link-button" @click="switchMode">
          {{ mode === "login" ? "Nie masz konta? Zarejestruj się" : "Masz konto? Zaloguj się" }}
        </button>
      </section>
    </main>
  `,
};
