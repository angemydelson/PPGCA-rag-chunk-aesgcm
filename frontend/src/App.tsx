import {
  BrowserRouter as Router,
  Routes,
  Route,
  Navigate,
} from "react-router-dom";
import { Toaster } from "react-hot-toast";
import HomePage from "./pages/HomePage";
import ChatPage from "./pages/ChatPage";
import SessionsPage from "./pages/SessionsPage";
import DocumentsPage from "./pages/DocumentsPage";
import StatsPage from "./pages/StatsPage";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import AnonymousModePage from "./pages/AnonymousModePage";
import AdminPage from "./pages/AdminPage";
import AdminChunksPage from "./pages/AdminChunksPage";
import AdminEmbeddingsPage from "./pages/AdminEmbeddingsPage";
import Layout from "./components/Layout";
import { useAuthStore } from "./stores/authStore";
import { useChatStore } from "./stores/chatStore";

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated } = useAuthStore();
  const { anonymousMode } = useChatStore();

  if (!isAuthenticated && !anonymousMode) {
    return <Navigate to="/login" replace />;
  }

  return <>{children}</>;
}

function AuthRequiredRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated } = useAuthStore();

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return <>{children}</>;
}

function App() {
  const { isAuthenticated } = useAuthStore();

  return (
    <Router>
      <Toaster
        position="top-right"
        toastOptions={{
          duration: 3000,
          style: {
            background: "#0F172A",
            color: "#fff",
          },
          success: {
            iconTheme: {
              primary: "#16A34A",
              secondary: "#fff",
            },
          },
        }}
      />
      <Routes>
        <Route
          path="/login"
          element={
            isAuthenticated ? <Navigate to="/" replace /> : <LoginPage />
          }
        />
        <Route
          path="/register"
          element={
            isAuthenticated ? <Navigate to="/" replace /> : <RegisterPage />
          }
        />
        <Route path="/anonymous" element={<AnonymousModePage />} />

        <Route path="/" element={<Layout />}>
          <Route
            index
            element={
              <ProtectedRoute>
                <HomePage />
              </ProtectedRoute>
            }
          />
          <Route
            path="chat"
            element={
              <ProtectedRoute>
                <ChatPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="documents"
            element={
              <ProtectedRoute>
                <DocumentsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="stats"
            element={
              <ProtectedRoute>
                <StatsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="sessions"
            element={
              <AuthRequiredRoute>
                <SessionsPage />
              </AuthRequiredRoute>
            }
          />
          <Route
            path="admin/chunks"
            element={
              <AuthRequiredRoute>
                <AdminChunksPage />
              </AuthRequiredRoute>
            }
          />
          <Route
            path="admin/embeddings"
            element={
              <AuthRequiredRoute>
                <AdminEmbeddingsPage />
              </AuthRequiredRoute>
            }
          />
          <Route
            path="admin"
            element={
              <AuthRequiredRoute>
                <AdminPage />
              </AuthRequiredRoute>
            }
          />
        </Route>
      </Routes>
    </Router>
  );
}

export default App;
