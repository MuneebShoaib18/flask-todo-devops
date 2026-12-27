"use strict";

const byId = (id) => document.getElementById(id);
let registering = false;

/** Call the backend API. Throws an Error with a readable message on failure. */
async function api(path, method = "GET", body = undefined) {
  const headers = body ? { "Content-Type": "application/json" } : {};
  if (method !== "GET") {
    headers["X-CSRFToken"] = (await api("/csrf")).token;
  }
  let response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers,
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new Error("Cannot reach the server. Check your connection and try again.");
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const error = new Error(data?.error ?? "The server is not available. Try again shortly.");
    error.status = response.status;
    throw error;
  }
  return data;
}

function showMessage(text) {
  byId("message").textContent = text;
  byId("message").hidden = !text;
}

/** Run an action, then show its error if it fails. */
async function attempt(action) {
  showMessage("");
  try {
    await action();
  } catch (error) {
    if (error.status === 401 && !byId("tasks-view").hidden) {
      showLogin();
    }
    showMessage(error.message);
  }
}

function setMode(isRegistering) {
  registering = isRegistering;
  const label = registering ? "Create account" : "Log in";
  byId("auth-title").textContent = label;
  byId("auth-submit").textContent = label;
  byId("auth-hint").hidden = !registering;
  byId("password").autocomplete = registering ? "new-password" : "current-password";
  byId("switch-text").textContent = registering ? "Already registered?" : "New here?";
  byId("switch-mode").textContent = registering ? "Log in instead" : "Create an account";
}

function showLogin() {
  byId("tasks-view").hidden = true;
  byId("account").hidden = true;
  byId("auth-view").hidden = false;
  byId("auth-form").reset();
  setMode(false);
}

async function showTasks(username) {
  byId("auth-view").hidden = true;
  byId("tasks-view").hidden = false;
  byId("account").hidden = false;
  byId("current-user").textContent = username;
  await refreshTasks();
}

async function refreshTasks() {
  const tasks = await api("/tasks");
  byId("task-list").replaceChildren(...tasks.map(taskRow));
  const open = tasks.filter((task) => !task.done).length;
  byId("summary").textContent = tasks.length
    ? `${open} of ${tasks.length} still to do`
    : "No tasks yet. Add your first one above.";
}

function taskRow(task) {
  const row = document.createElement("li");
  row.classList.toggle("done", task.done);

  const checkbox = document.createElement("input");
  checkbox.type = "checkbox";
  checkbox.id = `task-${task.id}`;
  checkbox.checked = task.done;
  checkbox.addEventListener("change", () =>
    attempt(async () => {
      try {
        await api(`/tasks/${task.id}`, "PATCH", { done: checkbox.checked });
      } catch (error) {
        checkbox.checked = task.done;
        throw error;
      }
      await refreshTasks();
    }));

  // textContent, never innerHTML: a task named "<script>" stays plain text.
  const label = document.createElement("label");
  label.htmlFor = checkbox.id;
  label.textContent = task.title;

  const remove = document.createElement("button");
  remove.type = "button";
  remove.className = "quiet";
  remove.textContent = "Delete";
  remove.setAttribute("aria-label", `Delete ${task.title}`);
  remove.addEventListener("click", () =>
    attempt(async () => {
      await api(`/tasks/${task.id}`, "DELETE");
      await refreshTasks();
    }));

  row.append(checkbox, label, remove);
  return row;
}

byId("switch-mode").addEventListener("click", () => {
  showMessage("");
  setMode(!registering);
});

byId("auth-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  await attempt(async () => {
    const user = await api(registering ? "/register" : "/login", "POST", {
      username: byId("username").value,
      password: byId("password").value,
    });
    await showTasks(user.username);
  });
});

byId("task-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  await attempt(async () => {
    await api("/tasks", "POST", { title: byId("task-title").value });
    byId("task-form").reset();
    await refreshTasks();
  });
});

byId("logout").addEventListener("click", () =>
  attempt(async () => {
    await api("/logout", "POST");
    showLogin();
  }));

async function start() {
  try {
    const user = await api("/me");
    await showTasks(user.username);
  } catch (error) {
    showLogin();
    if (error.status !== 401) {
      showMessage(error.message);
    }
  }
  const info = await api("/info").catch(() => null);
  byId("served-by").textContent = info?.served_by ?? "backend unavailable";
}

start().catch((error) => showMessage(error.message));
