import { useEffect, useRef, useState } from "react";
import {
  onAuthStateChanged,
  signOut,
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  signInWithPopup,
  updateProfile,
  sendPasswordResetEmail,
} from "firebase/auth";
import { auth, googleProvider } from "../lib/firebase";
import api from "../lib/api";
import { AuthContext } from "./auth-context";

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null); // backend (DB) user
  const [loading, setLoading] = useState(true);
  const [syncError, setSyncError] = useState("");
  const skipSync = useRef(false);

  const syncUser = async () => {
    const { data } = await api.post("/api/v1/auth/sync");
    setUser(data);
    setSyncError("");
    return data;
  };

  const refreshProfile = async () => {
    const { data } = await api.get("/api/v1/auth/me");
    setUser(data);
    return data;
  };

  useEffect(() => {
    const unsub = onAuthStateChanged(auth, async (fbUser) => {
      if (!fbUser) {
        setUser(null);
        setLoading(false);
        return;
      }
      if (skipSync.current) {
        setLoading(false);
        return;
      }
      try {
        await syncUser();
      } catch (err) {
        console.error("User sync failed", err);
        setUser(null);
        setSyncError("Could not reach the server. Please try again in a moment.");
      } finally {
        setLoading(false);
      }
    });
    return unsub;
  }, []);

  const login = (email, password) => signInWithEmailAndPassword(auth, email, password);

  const loginWithGoogle = () => signInWithPopup(auth, googleProvider);

  const signup = async ({ name, email, password }) => {
    skipSync.current = true;
    try {
      const cred = await createUserWithEmailAndPassword(auth, email, password);
      await updateProfile(cred.user, { displayName: name });
      await cred.user.getIdToken(true);
      await syncUser();
    } finally {
      skipSync.current = false;
    }
  };

  const resetPassword = (email) => sendPasswordResetEmail(auth, email);

  const logout = () => signOut(auth);

  return (
    <AuthContext.Provider
      value={{ user, loading, syncError, login, loginWithGoogle, signup, resetPassword, logout, refreshProfile }}
    >
      {children}
    </AuthContext.Provider>
  );
}

