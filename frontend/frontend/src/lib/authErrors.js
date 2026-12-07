// null = user ne khud popup band kiya, koi error dikhane ki zaroorat nahi
const MESSAGES = {
  "auth/invalid-credential": "Incorrect email or password.",
  "auth/user-not-found": "Incorrect email or password.",
  "auth/wrong-password": "Incorrect email or password.",
  "auth/invalid-email": "Please enter a valid email address.",
  "auth/email-already-in-use": "An account with this email already exists. Try logging in instead.",
  "auth/weak-password": "Password is too weak. Use at least 8 characters.",
  "auth/too-many-requests": "Too many attempts. Please wait a few minutes and try again.",
  "auth/network-request-failed": "Network error. Check your internet connection.",
  "auth/popup-blocked": "Popup was blocked by your browser. Please allow popups and try again.",
  "auth/account-exists-with-different-credential":
    "This email is already registered with a different sign-in method.",
  "auth/user-disabled": "This account has been disabled.",
  "auth/popup-closed-by-user": null,
  "auth/cancelled-popup-request": null,
};

export function getAuthError(err) {
  const code = err?.code;
  if (code && code in MESSAGES) return MESSAGES[code];
  return "Something went wrong. Please try again.";
}