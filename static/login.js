const loginForm = document.querySelector("#login-form");
const registerForm = document.querySelector("#register-form");
const authMessage = document.querySelector("#auth-message");
const tabs = [...document.querySelectorAll(".auth-tab")];

for (const tab of tabs) {
  tab.addEventListener("click", () => selectMode(tab.dataset.mode));
}

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  await submitAuth("/api/v1/auth/login", new FormData(loginForm));
});

registerForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const formData = new FormData(registerForm);
  const registration = {
    email: formData.get("email"),
    password: formData.get("password"),
    display_name: formData.get("display_name"),
  };
  const registered = await requestAuth("/api/v1/auth/register", registration);
  if (!registered) return;
  await submitAuth("/api/v1/auth/login", formData);
});

async function submitAuth(path, formData) {
  await requestAuth(path, {
    email: formData.get("email"),
    password: formData.get("password"),
  }, true);
}

async function requestAuth(path, payload, redirectOnSuccess = false) {
  setMessage("");
  const submitButtons = document.querySelectorAll(".auth-submit");
  submitButtons.forEach((button) => { button.disabled = true; });
  try {
    const response = await fetch(path, {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const body = await response.json();
    if (!response.ok) {
      throw new Error(body.detail || `Yêu cầu thất bại (${response.status}).`);
    }
    if (redirectOnSuccess) {
      window.location.replace("/");
    }
    return true;
  } catch (error) {
    setMessage(error instanceof Error ? error.message : "Không thể hoàn tất yêu cầu.");
    return false;
  } finally {
    submitButtons.forEach((button) => { button.disabled = false; });
  }
}

function selectMode(mode) {
  const isLogin = mode === "login";
  document.querySelector("#login-panel").hidden = !isLogin;
  document.querySelector("#register-panel").hidden = isLogin;
  document.querySelector("#login-tab").setAttribute("aria-selected", String(isLogin));
  document.querySelector("#register-tab").setAttribute("aria-selected", String(!isLogin));
  document.querySelector("#login-tab").classList.toggle("is-active", isLogin);
  document.querySelector("#register-tab").classList.toggle("is-active", !isLogin);
  document.querySelector("#auth-title").textContent = isLogin
    ? "Chào mừng trở lại"
    : "Tạo tài khoản mới";
  setMessage("");
}

function setMessage(message) {
  authMessage.textContent = message;
  authMessage.hidden = !message;
}
