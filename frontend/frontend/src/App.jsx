import { Suspense, lazy } from "react";
import { Routes, Route, Navigate } from "react-router-dom";
import Login from "./pages/Login";
import Signup from "./pages/Signup";
import ForgotPassword from "./pages/ForgotPassword";
import Dashboard from "./pages/Dashboard";
import Resume from "./pages/Resume";
import ResumeAnalysis from "./pages/ResumeAnalysis";
import Market from "./pages/Market";
import Today from "./pages/Today";
import Roadmap from "./pages/Roadmap";
import Onboarding from "./pages/Onboarding";
import RoleFit from "./pages/RoleFit";
import Interview from "./pages/Interview";
const Coding = lazy(() => import("./pages/Coding"));
import Profile from "./pages/Profile";
import NotFound from "./pages/NotFound";
import ProtectedRoute from "./components/ProtectedRoute";
import PublicRoute from "./components/PublicRoute";
import AppLayout from "./components/AppLayout";

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<PublicRoute><Login /></PublicRoute>} />
      <Route path="/signup" element={<PublicRoute><Signup /></PublicRoute>} />
      <Route path="/forgot-password" element={<PublicRoute><ForgotPassword /></PublicRoute>} />

      <Route element={<ProtectedRoute><AppLayout /></ProtectedRoute>}>
        <Route path="/onboarding" element={<Onboarding />} />
        <Route path="/today" element={<Today />} />
        <Route path="/roadmap" element={<Roadmap />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/resume" element={<Resume />} />
        <Route path="/resume/analysis/:id" element={<ResumeAnalysis />} />
        <Route path="/market" element={<Market />} />
        <Route path="/role-fit" element={<RoleFit />} />
        <Route path="/interview" element={<Interview />} />
        <Route path="/coding" element={<Suspense fallback={<div className="card-soft" role="status">Loading coding workspace…</div>}><Coding /></Suspense>} />
        <Route path="/profile" element={<Profile />} />
      </Route>

      <Route path="/" element={<Navigate to="/today" replace />} />
      <Route path="*" element={<NotFound />} />
     
    </Routes>
  );
}
