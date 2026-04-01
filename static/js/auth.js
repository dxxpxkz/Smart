function togglePassword(id) {
  const field = document.getElementById(id);
  field.type = field.type === "password" ? "text" : "password";
}

/* LOGIN VALIDATION */
function validateLogin() {
  let valid = true;
  const email = document.getElementById("loginEmail").value;
  const pass = document.getElementById("loginPassword").value;

  if (!email.includes("@")) {
    document.getElementById("loginEmailError").innerText = "Invalid email";
    valid = false;
  } else document.getElementById("loginEmailError").innerText = "";

  if (pass.length < 5) {
    document.getElementById("loginPassError").innerText = "Password too short";
    valid = false;
  } else document.getElementById("loginPassError").innerText = "";

  return valid;
}

/* REGISTER VALIDATION */
function validateRegister() {
  let valid = true;

  if (document.getElementById("name").value.length < 3) {
    document.getElementById("nameError").innerText = "Enter full name";
    valid = false;
  } else document.getElementById("nameError").innerText = "";

  if (!document.getElementById("email").value.includes("@")) {
    document.getElementById("emailError").innerText = "Invalid email";
    valid = false;
  } else document.getElementById("emailError").innerText = "";

  if (document.getElementById("password").value.length < 6) {
    document.getElementById("passError").innerText =
      "Password must be at least 6 characters";
    valid = false;
  } else document.getElementById("passError").innerText = "";

  return valid;
}

/* FORGOT PASSWORD */
function openForgot() {
  document.getElementById("forgotModal").style.display = "block";
}
function closeForgot() {
  document.getElementById("forgotModal").style.display = "none";
}
function sendReset() {
  alert("Password reset link sent to email (demo)");
  closeForgot();
}
