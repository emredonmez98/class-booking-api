<script setup lang="ts">
import { computed, ref } from "vue";
import { api, ApiError, type Attendee, type GymClass, type User } from "./api";

// The session token lives only in memory, not in localStorage: a page reload logs you out,
// but no script can read the token from storage.
const token = ref<string | null>(null);
const user = ref<User | null>(null);
const classes = ref<GymClass[]>([]);
const attendees = ref<{ gymClass: GymClass; list: Attendee[] } | null>(null);

const email = ref("");
const password = ref("");
const busy = ref(false);
const notice = ref<{ kind: "success" | "error"; text: string } | null>(null);

const isMember = computed(() => user.value?.role === "member");
const isAdmin = computed(() => user.value?.role === "admin");
const canSeeAttendees = computed(() => user.value?.role === "coach" || isAdmin.value);

const dateFormat = new Intl.DateTimeFormat(undefined, {
  weekday: "short",
  day: "numeric",
  month: "short",
  hour: "2-digit",
  minute: "2-digit",
});

/** Runs an action with a busy flag and shows any failure as a message. */
async function run(action: () => Promise<void>): Promise<void> {
  busy.value = true;
  notice.value = null;
  try {
    await action();
  } catch (error) {
    if (error instanceof ApiError && error.status === 401 && token.value) {
      // The session expired or was revoked: back to the login form.
      token.value = null;
      user.value = null;
    }
    const text = error instanceof ApiError ? error.message : "Could not reach the server.";
    notice.value = { kind: "error", text };
  } finally {
    busy.value = false;
  }
}

/** Like run(), for actions that need the logged-in user's token. */
function withSession(action: (sessionToken: string) => Promise<void>): Promise<void> {
  return run(async () => {
    if (token.value) await action(token.value);
  });
}

async function refresh(sessionToken: string): Promise<void> {
  [user.value, classes.value] = await Promise.all([
    api.me(sessionToken),
    api.classes(sessionToken),
  ]);
}

function login(): Promise<void> {
  return run(async () => {
    const session = await api.login(email.value, password.value);
    token.value = session.token;
    password.value = "";
    await refresh(session.token);
  });
}

function logout(): Promise<void> {
  return withSession(async (sessionToken) => {
    await api.logout(sessionToken);
    token.value = null;
    user.value = null;
    classes.value = [];
    attendees.value = null;
  });
}

function book(gymClass: GymClass): Promise<void> {
  return withSession(async (sessionToken) => {
    await api.book(sessionToken, gymClass.id);
    await refresh(sessionToken);
    notice.value = { kind: "success", text: `Booked ${gymClass.title}. One credit used.` };
  });
}

function showAttendees(gymClass: GymClass): Promise<void> {
  attendees.value = null;
  return withSession(async (sessionToken) => {
    const list = await api.attendees(sessionToken, gymClass.id);
    attendees.value = { gymClass, list };
  });
}

/** Admins only: the API refunds the member's credit. */
function cancelBooking(gymClass: GymClass, attendee: Attendee): Promise<void> {
  if (!window.confirm(`Cancel ${attendee.member_name}'s booking for ${gymClass.title}?`)) {
    return Promise.resolve();
  }
  return withSession(async (sessionToken) => {
    await api.cancelBooking(sessionToken, attendee.booking_id);
    await refresh(sessionToken);
    attendees.value = { gymClass, list: await api.attendees(sessionToken, gymClass.id) };
    notice.value = {
      kind: "success",
      text: `Cancelled ${attendee.member_name}'s booking. The credit was refunded.`,
    };
  });
}
</script>

<template>
  <main>
    <header>
      <h1>Class Booking</h1>
      <div v-if="user" class="account">
        <span>{{ user.full_name }} · {{ user.role }}</span>
        <strong v-if="isMember">{{ user.credit_balance }} credits</strong>
        <button type="button" :disabled="busy" @click="logout">Log out</button>
      </div>
    </header>

    <p v-if="notice" :class="['notice', notice.kind]" role="status">{{ notice.text }}</p>

    <form v-if="!user" class="login" @submit.prevent="login">
      <label>Email <input v-model="email" type="email" autocomplete="username" required /></label>
      <label>
        Password
        <input v-model="password" type="password" autocomplete="current-password" required />
      </label>
      <button type="submit" :disabled="busy">Log in</button>
      <p class="hint">Try mia@example.com. The README lists every demo account.</p>
    </form>

    <template v-else>
      <table>
        <thead>
          <tr>
            <th>Class</th>
            <th>Coach</th>
            <th>Starts</th>
            <th>Spots left</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="gymClass in classes" :key="gymClass.id">
            <td>{{ gymClass.title }}</td>
            <td>{{ gymClass.coach_name }}</td>
            <td>{{ dateFormat.format(new Date(gymClass.starts_at)) }}</td>
            <td>{{ gymClass.spots_left }} / {{ gymClass.capacity }}</td>
            <td class="actions">
              <button
                v-if="isMember"
                type="button"
                :disabled="busy || gymClass.spots_left === 0"
                @click="book(gymClass)"
              >
                Book
              </button>
              <button
                v-if="canSeeAttendees"
                type="button"
                :disabled="busy"
                @click="showAttendees(gymClass)"
              >
                Attendees
              </button>
            </td>
          </tr>
          <tr v-if="classes.length === 0">
            <td colspan="5">No upcoming classes.</td>
          </tr>
        </tbody>
      </table>

      <section v-if="attendees">
        <h2>Attendees: {{ attendees.gymClass.title }}</h2>
        <ul v-if="attendees.list.length" class="attendees">
          <li v-for="attendee in attendees.list" :key="attendee.booking_id">
            {{ attendee.member_name }}
            <button
              v-if="isAdmin"
              type="button"
              class="danger"
              :disabled="busy"
              @click="cancelBooking(attendees.gymClass, attendee)"
            >
              Cancel
            </button>
          </li>
        </ul>
        <p v-else>No bookings yet.</p>
      </section>
    </template>
  </main>
</template>

<style>
body {
  margin: 0;
  font-family: system-ui, sans-serif;
  color: #1f2328;
  background: #f6f7f9;
}

main {
  max-width: 760px;
  margin: 40px auto;
  padding: 0 16px;
}

header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.account {
  display: flex;
  align-items: center;
  gap: 12px;
}

button {
  padding: 6px 14px;
  border: 1px solid #2f6feb;
  border-radius: 6px;
  background: #2f6feb;
  color: #fff;
  font: inherit;
  cursor: pointer;
}

button.danger {
  border-color: #cf222e;
  background: #fff;
  color: #cf222e;
}

button:disabled {
  opacity: 0.5;
  cursor: default;
}

.login {
  display: grid;
  gap: 12px;
  max-width: 320px;
}

.login label {
  display: grid;
  gap: 4px;
}

.login input {
  padding: 8px;
  border: 1px solid #c8ccd1;
  border-radius: 6px;
  font: inherit;
}

.hint {
  color: #59636e;
  font-size: 0.9em;
}

table {
  width: 100%;
  border-collapse: collapse;
  background: #fff;
}

th,
td {
  padding: 10px 12px;
  border-bottom: 1px solid #e4e7eb;
  text-align: left;
}

.actions {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
}

.attendees li {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}

.notice {
  padding: 10px 12px;
  border-radius: 6px;
}

.notice.success {
  background: #dafbe1;
}

.notice.error {
  background: #ffebe9;
}
</style>
