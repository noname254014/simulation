import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router";
import { useAuth } from "../auth/AuthContext";
import { errorMessage } from "../lib/errors";
import { floatLoop, pulseLoop, staggerEntrance } from "../lib/animate";
import { DrumSun } from "../components/Ornaments";
import { ALL_MODULES } from "../lib/analysisModules";

export function AuthPage({ mode }: { mode: "login" | "register" }) {
  const registering = mode === "register";
  const { signIn, signUp } = useAuth();
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const artRef = useRef<HTMLElement>(null);
  const formRef = useRef<HTMLDivElement>(null);
  const orbRefs = useRef<(HTMLSpanElement | null)[]>([]);

  useEffect(() => {
    if (artRef.current) staggerEntrance(artRef.current, 90);
    if (formRef.current) staggerEntrance(formRef.current, 70);
    const anims = orbRefs.current.flatMap((orb, index) =>
      [floatLoop(orb, 20 + index * 10, 5000 + index * 1400), pulseLoop(orb, 3200 + index * 800)]
        .filter((a): a is NonNullable<typeof a> => Boolean(a)),
    );
    return () => anims.forEach((a) => a.cancel());
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setPending(true);
    try {
      if (registering) await signUp(name, email, password);
      else await signIn(email, password);
      navigate("/", { replace: true });
    } catch (reason) {
      setError(errorMessage(reason));
    } finally {
      setPending(false);
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-art" ref={artRef}>
        <span
          className="auth-orb auth-orb-1"
          data-no-animate
          ref={(el) => { orbRefs.current[0] = el; }}
        />
        <span
          className="auth-orb auth-orb-2"
          data-no-animate
          ref={(el) => { orbRefs.current[1] = el; }}
        />
        <span
          className="auth-orb auth-orb-3"
          data-no-animate
          ref={(el) => { orbRefs.current[2] = el; }}
        />
        <div className="brand auth-brand">
          <span className="brand-mark"><DrumSun size={40} /></span>
          <div>
            <strong>Hanoi City OS</strong>
            <span>Sa bàn Thăng Long</span>
          </div>
        </div>
        <div className="auth-art-copy">
          <div className="eyebrow eyebrow-light">HỆ THỐNG ĐÔ THỊ</div>
          <h1>Hiểu thành phố.<br />Thử nghiệm an toàn.</h1>
          <p>
            Mô phỏng giao thông và thủy văn trên dữ liệu tổng hợp, có thể lặp lại và
            kiểm tra cân bằng.
          </p>
          <div className="auth-art-metrics">
            <span><strong>05 s</strong><small>Bước CTM</small></span>
            <span><strong>03</strong><small>Ô lưu vực</small></span>
            <span><strong>{ALL_MODULES.length}</strong><small>Module phân tích</small></span>
          </div>
        </div>
        <div className="auth-art-footer">Môi trường cục bộ — không dùng cho vận hành thực tế</div>
      </section>
      <section className="auth-form-side">
        <div className="auth-form-wrap" ref={formRef}>
          <div className="eyebrow">{registering ? "TẠO KHÔNG GIAN LÀM VIỆC" : "CHÀO MỪNG TRỞ LẠI"}</div>
          <h2>{registering ? "Tạo tài khoản" : "Đăng nhập"}</h2>
          <p className="auth-intro">
            {registering
              ? "Tài khoản mới chỉ có quyền xem. Quản trị viên cấp vai trò analyst để tạo và chạy kịch bản."
              : "Đăng nhập để tiếp tục với các kịch bản mô phỏng của bạn."}
          </p>
          {error && <div className="notice notice-error" role="alert">{error}</div>}
          <form className="form-stack" onSubmit={(event) => void submit(event)}>
            {registering && (
              <label className="field">
                <span>Họ tên</span>
                <input
                  autoComplete="name"
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  minLength={2}
                  maxLength={80}
                  required
                />
              </label>
            )}
            <label className="field">
              <span>{registering ? "Email" : "Email hoặc tên đăng nhập"}</span>
              <input
                type={registering ? "email" : "text"}
                autoComplete={registering ? "email" : "username"}
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                maxLength={254}
                required
              />
            </label>
            <label className="field">
              <span>Mật khẩu</span>
              <input
                type="password"
                autoComplete={registering ? "new-password" : "current-password"}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                minLength={10}
                maxLength={128}
                required
              />
              {registering && <small>Tối thiểu 10 ký tự.</small>}
            </label>
            <button className="button button-primary button-wide" disabled={pending}>
              {pending ? "Đang xử lý…" : registering ? "Tạo tài khoản" : "Đăng nhập"}
            </button>
          </form>
          <div className="auth-switch">
            {registering ? "Đã có tài khoản?" : "Chưa có tài khoản?"}{" "}
            <Link to={registering ? "/login" : "/register"}>
              {registering ? "Đăng nhập" : "Tạo tài khoản"}
            </Link>
          </div>
          <div className="auth-local-note">
            Phiên đăng nhập được lưu bằng cookie HttpOnly trên MongoDB.
          </div>
        </div>
      </section>
    </main>
  );
}
