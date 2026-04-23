import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  loginEncrypted,
  register,
  verifyEmail,
  requestPasswordReset,
  resetPassword,
} from "../api/authApi";

type Phase = "login" | "register" | "verify" | "forgot" | "reset";

const SUBTITLE: Record<Phase, string> = {
  login: "登录到您的账户",
  register: "创建新账户",
  verify: "验证您的邮箱",
  forgot: "找回密码",
  reset: "设置新密码",
};

export default function LoginPage({ onAuth, darkMode, toggleDarkMode }: { onAuth: (token: string) => void; darkMode: boolean; toggleDarkMode: () => void }) {
  const [phase, setPhase] = useState<Phase>("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPw, setConfirmPw] = useState("");
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [newPw, setNewPw] = useState("");
  const [info, setInfo] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const clearMsg = () => { setError(""); setInfo(""); };

  const goPhase = (p: Phase) => {
    clearMsg();
    setCode("");
    setNewPw("");
    setConfirmPw("");
    setPhase(p);
  };

  const submit = async () => {
    clearMsg();
    setLoading(true);
    try {
      switch (phase) {
        case "login": {
          if (!username.trim() || !password) { setError("请输入用户名和密码"); break; }
          const res = await loginEncrypted(username.trim(), password);
          onAuth(res.access_token);
          navigate("/");
          break;
        }
        case "register": {
          if (!username.trim() || !password) { setError("请输入用户名和密码"); break; }
          if (password !== confirmPw) { setError("两次输入的密码不一致"); break; }
          const res = await register(username.trim(), password, email.trim());
          if (email.trim()) {
            setInfo(res.verify_code_dev
              ? `注册成功！验证码(dev): ${res.verify_code_dev}`
              : "注册成功！验证码已发送至邮箱");
            goPhase("verify");
            setInfo(res.verify_code_dev
              ? `验证码(dev): ${res.verify_code_dev}`
              : "验证码已发送至邮箱，请查收");
          } else {
            onAuth(res.access_token);
            navigate("/");
          }
          break;
        }
        case "verify": {
          if (!code.trim()) { setError("请输入验证码"); break; }
          const res = await verifyEmail(username.trim(), code.trim());
          setInfo(res.message);
          setTimeout(() => goPhase("login"), 1500);
          break;
        }
        case "forgot": {
          if (!email.trim()) { setError("请输入注册时使用的邮箱"); break; }
          const res = await requestPasswordReset(email.trim());
          const devCode = res.reset_code_dev;
          goPhase("reset");
          setInfo(devCode
            ? `重置码(dev): ${res.reset_code_dev}`
            : "重置码已发送至邮箱，请查收");
          break;
        }
        case "reset": {
          if (!code.trim() || !newPw) { setError("请输入重置码和新密码"); break; }
          const res = await resetPassword(email.trim(), code.trim(), newPw);
          setInfo(res.message);
          setTimeout(() => goPhase("login"), 1500);
          break;
        }
      }
    } catch (err: unknown) {
      const e = err as { response?: { data?: { detail?: string } }; message?: string };
      setError(e?.response?.data?.detail || e?.message || "操作失败");
    } finally {
      setLoading(false);
    }
  };

  const btnLabel: Record<Phase, string> = {
    login: "登录",
    register: "注册",
    verify: "验证",
    forgot: "发送重置码",
    reset: "重置密码",
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-6 bg-gradient-to-b from-apple-gray-50 to-apple-gray-100 dark:from-apple-gray-950 dark:to-apple-gray-900">
      {/* 主题切换按钮 */}
      <button 
        onClick={toggleDarkMode} 
        className="absolute top-4 right-4 p-2 rounded-full bg-apple-gray-200 dark:bg-apple-gray-800 hover:bg-apple-gray-300 dark:hover:bg-apple-gray-700 transition-colors"
        aria-label="切换主题"
      >
        {darkMode ? (
          <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5 text-apple-gray-600 dark:text-apple-gray-300" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z" />
          </svg>
        ) : (
          <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5 text-apple-gray-600 dark:text-apple-gray-300" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z" />
          </svg>
        )}
      </button>

      <div className="w-full max-w-md bg-white dark:bg-apple-gray-900 rounded-apple-lg shadow-apple-lg p-8 border border-apple-gray-200 dark:border-apple-gray-800">
        {/* Logo */}
        <div className="text-center mb-7">
          <div className="text-apple-yellow text-xs font-semibold uppercase tracking-widest">
            FSAG
          </div>
          <div className="text-apple-gray-900 dark:text-apple-gray-100 text-2xl font-bold mt-1">
            Investability Lab
          </div>
          <div className="text-apple-gray-500 dark:text-apple-gray-400 text-sm mt-2">
            {SUBTITLE[phase]}
          </div>
        </div>

        {/* Form */}
        <div className="space-y-4">
          {/* username — login / register / verify */}
          {(phase === "login" || phase === "register" || phase === "verify") && (
            <div>
              <label className="apple-label">用户名</label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && phase === "login" && submit()}
                placeholder="请输入用户名"
                autoComplete="username"
                className="apple-input"
              />
            </div>
          )}

          {/* password — login / register */}
          {(phase === "login" || phase === "register") && (
            <div>
              <label className="apple-label">密码</label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && phase === "login" && submit()}
                placeholder="请输入密码"
                autoComplete={phase === "register" ? "new-password" : "current-password"}
                className="apple-input"
              />
            </div>
          )}

          {/* confirm password — register */}
          {phase === "register" && (
            <div>
              <label className="apple-label">确认密码</label>
              <input
                type="password"
                value={confirmPw}
                onChange={(e) => setConfirmPw(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && submit()}
                placeholder="请再次输入密码"
                autoComplete="new-password"
                className="apple-input"
              />
            </div>
          )}

          {/* email — register / forgot / reset */}
          {(phase === "register" || phase === "forgot" || phase === "reset") && (
            <div>
              <label className="apple-label">
                邮箱{phase === "register" ? "（可选，用于找回密码）" : ""}
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && phase === "forgot" && submit()}
                placeholder="请输入邮箱"
                autoComplete="email"
                className="apple-input"
              />
            </div>
          )}

          {/* verification / reset code */}
          {(phase === "verify" || phase === "reset") && (
            <div>
              <label className="apple-label">
                {phase === "verify" ? "邮箱验证码" : "重置码"}
              </label>
              <input
                type="text"
                value={code}
                onChange={(e) => setCode(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && submit()}
                placeholder="请输入6位验证码"
                autoComplete="one-time-code"
                inputMode="numeric"
                maxLength={6}
                className="apple-input"
              />
            </div>
          )}

          {/* new password — reset */}
          {phase === "reset" && (
            <div>
              <label className="apple-label">新密码</label>
              <input
                type="password"
                value={newPw}
                onChange={(e) => setNewPw(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && submit()}
                placeholder="请输入新密码"
                autoComplete="new-password"
                className="apple-input"
              />
            </div>
          )}

          {/* info message */}
          {info && (
            <div className="bg-apple-green/10 border border-apple-green/30 rounded-apple p-3 text-apple-green text-sm">
              {info}
            </div>
          )}

          {/* error message */}
          {error && (
            <div className="bg-apple-red/10 border border-apple-red/30 rounded-apple p-3 text-apple-red text-sm">
              {error}
            </div>
          )}

          <button
            onClick={submit}
            disabled={loading}
            className="mt-1 w-full apple-button apple-button-primary"
          >
            {loading ? "处理中..." : btnLabel[phase]}
          </button>

          {/* Forgot password link — login phase only */}
          {phase === "login" && (
            <div className="text-right">
              <button
                onClick={() => goPhase("forgot")}
                className="text-apple-gray-500 dark:text-apple-gray-400 text-sm hover:text-apple-blue dark:hover:text-apple-blue underline"
              >
                忘记密码？
              </button>
            </div>
          )}

          {/* ECC badge */}
          <div className="flex items-center justify-center gap-2 text-apple-gray-500 dark:text-apple-gray-400 text-xs mt-1">
            <svg width="12" height="12" viewBox="0 0 16 16" fill="none" className="flex-shrink-0">
              <path
                d="M8 1a4 4 0 0 0-4 4v3H3a1 1 0 0 0-1 1v5a1 1 0 0 0 1 1h10a1 1 0 0 0 1-1V9a1 1 0 0 0-1-1h-1V5a4 4 0 0 0-4-4zm2 7H6V5a2 2 0 1 1 4 0v3z"
                fill="currentColor"
              />
            </svg>
            ECC P-256 端到端加密传输
          </div>
        </div>

        {/* Bottom navigation */}
        <div className="text-center mt-5">
          {(phase === "login" || phase === "register") && (
            <>
              <span className="text-apple-gray-500 dark:text-apple-gray-400 text-sm">
                {phase === "register" ? "已有账户？" : "没有账户？"}
              </span>
              <button
                onClick={() => goPhase(phase === "register" ? "login" : "register")}
                className="text-apple-blue font-semibold text-sm ml-1"
              >
                {phase === "register" ? "去登录" : "注册"}
              </button>
            </>
          )}

          {(phase === "verify" || phase === "forgot" || phase === "reset") && (
            <button
              onClick={() => goPhase("login")}
              className="text-apple-blue font-semibold text-sm"
            >
              返回登录
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
