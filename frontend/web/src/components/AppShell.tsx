import { useEffect, useRef, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router";
import { useDispatch } from "react-redux";
import { useAuth } from "../auth/AuthContext";
import { api, useHealthQuery } from "../api/api";
import { errorMessage } from "../lib/errors";
import { subscribeRunEvents } from "../lib/runEvents";
import {
  headingReveal,
  navSettle,
  pageTimeline,
  pulseLoop,
  revealOnScroll,
  scrollProgress,
} from "../lib/animate";
import { LoadingScreen, Notice } from "./Ui";

const navigation = [
  { to: "/", label: "Tổng quan", short: "01", end: true },
  { to: "/network", label: "Mạng & lưu vực", short: "02" },
  { to: "/scenarios", label: "Kịch bản", short: "03" },
  { to: "/runs", label: "Lượt mô phỏng", short: "04" },
  { to: "/analysis", label: "Phân tích", short: "05" },
  { to: "/globe3d", label: "3D", short: "06" },
];

export function AppShell() {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);
  const [logoutError, setLogoutError] = useState("");
  const health = useHealthQuery();
  const location = useLocation();
  const pageRef = useRef<HTMLElement>(null);
  const progressRef = useRef<HTMLDivElement>(null);
  const sidebarRef = useRef<HTMLElement>(null);
  const stateDotRef = useRef<HTMLSpanElement>(null);
  const dispatch = useDispatch();

  // Choreographed route entrance: heading word-reveal, panel timeline,
  // then scroll reveals for below-fold panels.
  useEffect(() => {
    const el = pageRef.current;
    if (el) {
      pageTimeline(el);
      headingReveal(el);
      const t = window.setTimeout(() => revealOnScroll(el), 650);
      return () => window.clearTimeout(t);
    }
  }, [location.pathname]);

  // Spring-settle the sidebar link that just became active.
  useEffect(() => {
    const active = sidebarRef.current?.querySelector<HTMLElement>(".nav-link.active");
    if (active) navSettle(active);
  }, [location.pathname]);

  // Gentle breathe on the health status dot while services are online.
  useEffect(() => {
    const anim = pulseLoop(stateDotRef.current, 2600);
    return () => {
      anim?.cancel();
    };
  }, [health.isSuccess]);

  // Thin accent progress bar under the topbar.
  useEffect(() => scrollProgress(progressRef.current), []);

  // Live updates: WebSocket run events invalidate the "Run" RTK Query tag
  // so run lists/details refresh without manual reload.
  useEffect(() => {
    if (!user) return;
    return subscribeRunEvents((event) => {
      if (event.type.startsWith("simulation.run.")) {
        dispatch(api.util.invalidateTags(["Run"]));
      }
    });
  }, [user, dispatch]);

  if (!user) return <LoadingScreen label="Đang tải tài khoản…" />;

  async function logout() {
    setLogoutError("");
    try {
      await signOut();
      navigate("/login", { replace: true });
    } catch (error) {
      setLogoutError(errorMessage(error));
    }
  }

  return (
    <div className="app-shell">
      <aside className={`sidebar ${menuOpen ? "sidebar-open" : ""}`} ref={sidebarRef}>
        <div className="brand">
          <div className="brand-mark">H</div>
          <div>
            <strong>HANOI CITY OS</strong>
            <span>SIMULATION CONSOLE</span>
          </div>
        </div>
        <div className="sidebar-label">KHÔNG GIAN LÀM VIỆC</div>
        <nav className="side-nav" aria-label="Điều hướng chính">
          {navigation.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={"end" in item ? item.end : false}
              className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
              onClick={() => setMenuOpen(false)}
            >
              <span className="nav-index">{item.short}</span>
              <span>{item.label}</span>
            </NavLink>
          ))}
          {user.role === "admin" && (
            <NavLink
              to="/admin/users"
              className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
              onClick={() => setMenuOpen(false)}
            >
              <span className="nav-index">07</span>
              <span>Quản trị người dùng</span>
            </NavLink>
          )}
        </nav>
        <div className="sidebar-bottom">
          <div className={`service-state ${health.isSuccess ? "online" : "offline"}`}>
            <span className="state-dot" ref={stateDotRef} />
            <div>
              <strong>{health.isSuccess ? "Hệ thống sẵn sàng" : "Đang kết nối dịch vụ"}</strong>
              <small>
                {health.isError ? errorMessage(health.error) : "API · MongoDB · Simulator"}
              </small>
            </div>
          </div>
          <p className="prototype-note">
            Dữ liệu demo tổng hợp · Không dùng cho điều hành thực tế
          </p>
        </div>
      </aside>

      {menuOpen && (
        <button
          className="sidebar-backdrop"
          aria-label="Đóng điều hướng"
          onClick={() => setMenuOpen(false)}
        />
      )}
      <div className="main-column">
        <header className="topbar">
          <button
            className="mobile-menu-button"
            aria-label="Mở điều hướng"
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((open) => !open)}
          >
            <span />
            <span />
          </button>
          <div className="breadcrumb">
            <span>HANOI</span>
            <span className="breadcrumb-divider">/</span>
            <span>OPERATIONS LAB</span>
          </div>
          <div className="profile-menu">
            <div className="avatar">{user.name.slice(0, 1).toUpperCase()}</div>
            <div className="profile-copy">
              <strong>{user.name}</strong>
              <span>{user.role}</span>
            </div>
            <button className="text-button" onClick={() => void logout()}>
              Đăng xuất
            </button>
          </div>
        </header>
        <div className="scroll-progress" ref={progressRef} aria-hidden="true" />
        <main className="page-content" ref={pageRef}>
          {logoutError && <Notice tone="error">{logoutError}</Notice>}
          <Outlet />
        </main>
        <footer className="page-footer">
          <span>Hanoi City OS · Local simulation environment</span>
          <span>Model validity: synthetic / uncalibrated</span>
        </footer>
      </div>
    </div>
  );
}
