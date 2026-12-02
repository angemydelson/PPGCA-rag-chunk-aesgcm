import { useState, useEffect } from "react";
import {
  UserPlus,
  Trash2,
  Shield,
  User,
  Mail,
  RefreshCw,
  AlertCircle,
} from "lucide-react";
import { useAuthStore } from "../stores/authStore";
import { apiService } from "../services/api";
import toast from "react-hot-toast";
import clsx from "clsx";
import AdminNav from "../components/AdminNav";

interface UserData {
  user_id: string;
  username: string;
  email: string;
  role: "user" | "admin";
  created_at: string;
  is_active: boolean;
}

interface NewUserForm {
  username: string;
  email: string;
  password: string;
  role: "user" | "admin";
}

export default function AdminPage() {
  const { user: currentUser } = useAuthStore();
  const [users, setUsers] = useState<UserData[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [newUser, setNewUser] = useState<NewUserForm>({
    username: "",
    email: "",
    password: "",
    role: "user",
  });

  useEffect(() => {
    loadUsers();
  }, []);

  const loadUsers = async () => {
    try {
      setLoading(true);
      const response = await apiService.getAllUsers();
      setUsers(response.users);
    } catch (error: any) {
      toast.error(error.response?.data?.error || "Erro ao carregar usuários");
    } finally {
      setLoading(false);
    }
  };

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!newUser.username || !newUser.email || !newUser.password) {
      toast.error("Preencha todos os campos");
      return;
    }

    try {
      await apiService.createUser(newUser);
      toast.success("Usuário criado com sucesso!");
      setNewUser({ username: "", email: "", password: "", role: "user" });
      setShowCreateForm(false);
      loadUsers();
    } catch (error: any) {
      toast.error(error.response?.data?.error || "Erro ao criar usuário");
    }
  };

  const handleDeleteUser = async (userId: string, username: string) => {
    if (userId === currentUser?.user_id) {
      toast.error("Você não pode deletar sua própria conta");
      return;
    }

    if (!confirm(`Tem certeza que deseja deletar o usuário "${username}"?`)) {
      return;
    }

    try {
      await apiService.deleteUser(userId);
      toast.success("Usuário deletado com sucesso!");
      loadUsers();
    } catch (error: any) {
      toast.error(error.response?.data?.error || "Erro ao deletar usuário");
    }
  };

  const handleToggleRole = async (userId: string, currentRole: string) => {
    if (userId === currentUser?.user_id) {
      toast.error("Você não pode alterar seu próprio role");
      return;
    }

    const newRole = currentRole === "admin" ? "user" : "admin";

    try {
      await apiService.updateUserRole(userId, newRole);
      toast.success(`Role alterado para ${newRole} com sucesso!`);
      loadUsers();
    } catch (error: any) {
      toast.error(error.response?.data?.error || "Erro ao alterar role");
    }
  };

  if (currentUser?.role !== "admin") {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <AlertCircle size={64} className="mx-auto text-red-500 mb-4" />
          <h2 className="metric-value text-2xl mb-2">
            Acesso Negado
          </h2>
          <p className="text-text-secondary">
            Você não tem permissão para acessar esta página.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="page-shell max-w-7xl">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4 mb-6 sm:mb-8">
        <div className="min-w-0">
          <h1 className="page-title flex items-center gap-2 sm:gap-3">
            <Shield className="text-uffs-green shrink-0" size={28} />
            Administração
          </h1>
          <p className="text-text-secondary mt-2 text-sm sm:text-base">
            Gerencie usuários, permissões e acesse o painel de chunks
          </p>
        </div>

        <div className="flex flex-wrap gap-2 sm:gap-3 shrink-0">
          <button
            onClick={loadUsers}
            disabled={loading}
            className="btn-secondary !py-2 !px-3 sm:!px-4 text-sm"
          >
            <RefreshCw size={18} className={loading ? "animate-spin" : ""} />
            <span className="hidden xs:inline">Atualizar</span>
          </button>

          <button
            onClick={() => setShowCreateForm(!showCreateForm)}
            className="btn-primary !py-2 !px-3 sm:!px-4 text-sm"
          >
            <UserPlus size={18} />
            <span>Novo</span>
            <span className="hidden sm:inline">Usuário</span>
          </button>
        </div>
      </div>

      <AdminNav />

      {/* Create User Form */}
      {showCreateForm && (
        <div className="card-surface p-4 sm:p-6 mb-6 border-2 border-uffs-green">
          <h2 className="section-title mb-4">
            Criar Novo Usuário
          </h2>

          <form onSubmit={handleCreateUser} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="form-label">
                  Usuário
                </label>
                <input
                  type="text"
                  value={newUser.username}
                  onChange={(e) =>
                    setNewUser({ ...newUser, username: e.target.value })
                  }
                  className="input-field w-full px-4 py-2"
                  placeholder="nome_usuario"
                />
              </div>

              <div>
                <label className="form-label">
                  Email
                </label>
                <input
                  type="email"
                  value={newUser.email}
                  onChange={(e) =>
                    setNewUser({ ...newUser, email: e.target.value })
                  }
                  className="input-field w-full px-4 py-2"
                  placeholder="usuario@exemplo.com"
                />
              </div>

              <div>
                <label className="form-label">
                  Senha
                </label>
                <input
                  type="password"
                  value={newUser.password}
                  onChange={(e) =>
                    setNewUser({ ...newUser, password: e.target.value })
                  }
                  className="input-field w-full px-4 py-2"
                  placeholder="••••••••"
                />
              </div>

              <div>
                <label className="form-label">
                  Tipo de Usuário
                </label>
                <select
                  value={newUser.role}
                  onChange={(e) =>
                    setNewUser({
                      ...newUser,
                      role: e.target.value as "user" | "admin",
                    })
                  }
                  className="input-field w-full px-4 py-2"
                >
                  <option value="user">Usuário Normal</option>
                  <option value="admin">Administrador</option>
                </select>
              </div>
            </div>

            <div className="flex gap-3 justify-end">
              <button
                type="button"
                onClick={() => {
                  setShowCreateForm(false);
                  setNewUser({
                    username: "",
                    email: "",
                    password: "",
                    role: "user",
                  });
                }}
                className="px-4 py-2 bg-slate-200 text-text-primary font-medium rounded-lg hover:bg-slate-300 transition-colors"
              >
                Cancelar
              </button>
              <button
                type="submit"
                className="px-4 py-2 bg-uffs-green text-white rounded-lg hover:bg-uffs-green/80 transition-colors"
              >
                Criar Usuário
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Users List */}
      {loading ? (
        <div className="text-center py-12">
          <RefreshCw
            size={48}
            className="mx-auto text-uffs-green animate-spin mb-4"
          />
          <p className="text-text-secondary">
            Carregando usuários...
          </p>
        </div>
      ) : users.length === 0 ? (
        <div className="text-center py-12 card-surface">
          <User size={48} className="mx-auto text-text-muted mb-4" />
          <p className="text-text-secondary">
            Nenhum usuário encontrado
          </p>
        </div>
      ) : (
        <div className="card-surface overflow-hidden">
          {/* Mobile cards */}
          <div className="md:hidden divide-y divide-border">
            {users.map((user) => (
              <div
                key={user.user_id}
                className={clsx(
                  "p-4 space-y-3",
                  user.user_id === currentUser?.user_id &&
                    "bg-blue-50/80 dark:bg-blue-950/30"
                )}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <User size={16} className="text-text-muted shrink-0" />
                      <span className="font-semibold text-text-primary truncate">
                        {user.username}
                      </span>
                      {user.user_id === currentUser?.user_id && (
                        <span className="text-[10px] bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-100 px-2 py-0.5 rounded font-semibold">
                          Você
                        </span>
                      )}
                    </div>
                    <p className="text-sm text-text-secondary mt-1 break-all">
                      {user.email}
                    </p>
                    <p className="text-meta mt-1">
                      {new Date(user.created_at).toLocaleDateString("pt-BR")}
                    </p>
                  </div>
                </div>
                <div className="flex flex-wrap gap-2">
                  <button
                    onClick={() => handleToggleRole(user.user_id, user.role)}
                    disabled={user.user_id === currentUser?.user_id}
                    className={clsx(
                      "flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold touch-manipulation",
                      user.role === "admin"
                        ? "bg-red-100 text-red-800"
                        : "bg-green-100 text-green-800",
                      user.user_id === currentUser?.user_id &&
                        "opacity-50 cursor-not-allowed"
                    )}
                  >
                    <Shield size={14} />
                    {user.role === "admin" ? "Admin" : "Usuário"}
                  </button>
                  <button
                    onClick={() =>
                      handleDeleteUser(user.user_id, user.username)
                    }
                    disabled={user.user_id === currentUser?.user_id}
                    className={clsx(
                      "flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium touch-manipulation",
                      user.user_id === currentUser?.user_id
                        ? "bg-slate-200 text-text-caption cursor-not-allowed"
                        : "bg-red-100 text-red-700"
                    )}
                  >
                    <Trash2 size={14} />
                    Deletar
                  </button>
                </div>
              </div>
            ))}
          </div>

          {/* Desktop table */}
          <div className="hidden md:block overflow-x-auto">
            <table className="w-full min-w-[640px]">
              <thead className="bg-slate-200 dark:bg-slate-700">
                <tr>
                  <th className="px-4 lg:px-6 py-3 text-left table-head">
                    Usuário
                  </th>
                  <th className="px-4 lg:px-6 py-3 text-left table-head">
                    Email
                  </th>
                  <th className="px-4 lg:px-6 py-3 text-left table-head">
                    Role
                  </th>
                  <th className="px-4 lg:px-6 py-3 text-left table-head hidden lg:table-cell">
                    Criado em
                  </th>
                  <th className="px-4 lg:px-6 py-3 text-left table-head">
                    Ações
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-300 dark:divide-slate-600">
                {users.map((user) => (
                  <tr
                    key={user.user_id}
                    className={clsx(
                      "hover:bg-slate-100 dark:hover:bg-slate-800/50 transition-colors",
                      user.user_id === currentUser?.user_id &&
                        "bg-blue-50 dark:bg-blue-950/30"
                    )}
                  >
                    <td className="px-4 lg:px-6 py-4 whitespace-nowrap">
                      <div className="flex items-center gap-2">
                        <User size={18} className="text-text-muted" />
                        <span className="text-sm font-medium text-uffs-navy">
                          {user.username}
                        </span>
                        {user.user_id === currentUser?.user_id && (
                          <span className="text-xs bg-blue-100 text-blue-800 px-2 py-0.5 rounded">
                            Você
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="px-4 lg:px-6 py-4 whitespace-nowrap">
                      <div className="flex items-center gap-2 text-sm text-text-secondary">
                        <Mail size={16} className="shrink-0" />
                        <span className="truncate max-w-[200px]">{user.email}</span>
                      </div>
                    </td>
                    <td className="px-4 lg:px-6 py-4 whitespace-nowrap">
                      <button
                        onClick={() =>
                          handleToggleRole(user.user_id, user.role)
                        }
                        disabled={user.user_id === currentUser?.user_id}
                        className={clsx(
                          "flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold transition-colors",
                          user.role === "admin"
                            ? "bg-red-100 text-red-800 hover:bg-red-200"
                            : "bg-green-100 text-green-800 hover:bg-green-200",
                          user.user_id === currentUser?.user_id &&
                            "opacity-50 cursor-not-allowed"
                        )}
                      >
                        <Shield size={14} />
                        {user.role === "admin" ? "Admin" : "Usuário"}
                      </button>
                    </td>
                    <td className="px-4 lg:px-6 py-4 whitespace-nowrap text-sm text-text-secondary hidden lg:table-cell">
                      {new Date(user.created_at).toLocaleDateString("pt-BR")}
                    </td>
                    <td className="px-4 lg:px-6 py-4 whitespace-nowrap">
                      <button
                        onClick={() =>
                          handleDeleteUser(user.user_id, user.username)
                        }
                        disabled={user.user_id === currentUser?.user_id}
                        className={clsx(
                          "flex items-center gap-2 px-3 py-1 rounded-lg text-sm font-medium transition-colors",
                          user.user_id === currentUser?.user_id
                            ? "bg-slate-200 text-text-caption cursor-not-allowed"
                            : "bg-red-100 text-red-700 hover:bg-red-200"
                        )}
                      >
                        <Trash2 size={16} />
                        Deletar
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Stats */}
      <div className="mt-6 grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="card-surface p-4 border-l-4 border-uffs-blue">
          <p className="metric-label">
            Total de Usuários
          </p>
          <p className="metric-value text-2xl">
            {users.length}
          </p>
        </div>
        <div className="card-surface p-4 border-l-4 border-red-500">
          <p className="metric-label">
            Administradores
          </p>
          <p className="metric-value text-2xl">
            {users.filter((u) => u.role === "admin").length}
          </p>
        </div>
        <div className="card-surface p-4 border-l-4 border-green-500">
          <p className="metric-label">
            Usuários Normais
          </p>
          <p className="metric-value text-2xl">
            {users.filter((u) => u.role === "user").length}
          </p>
        </div>
      </div>
    </div>
  );
}
