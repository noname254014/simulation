import { useEffect, useRef, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router";
import { useDispatch } from "react-redux";
import { useAuth } from "../auth/AuthContext";
import { api, useHealthQuery } from "../api/api";
import { errorMessage } from "../lib/errors";
import { subscribeRunEvents } from "../lib/runEvents";
import { navSettle, pulseLoop, scrollProgress } from "../lib/animate";
import { LoadingScreen, Notice, ThemeToggle } from "./Ui";
import { ChapterIcon, DrumSun, type IconName } from "./Ornaments";

interface Chapter {
  to: string;
  /** chronicle name (design spec, roadmap section 14) */
  chapter: string;
  /** what the page does */
  label: string;
  icon: IconName;
  end?: boolean;
}

const GROUPS: { title: string; items: Chapter[] }[] = [
  {
    title: "Sa bàn",
    items: [
      { to: "/", chapter: "Cổng thành", label: "Tổng quan", icon: "gate", end: true },
      { to: "/hanoi-live", chapter: "Sa bàn sống", label: "Hà Nội sống", icon: "diorama" },
      { to: "/hanoi3d", chapter: "Vọng lâu", label: "Hà Nội 3D · phát lại", icon: "tower" },
      { to: "/globe3d", chapter: "Địa dư", label: "Địa cầu 3D", icon: "globe" },
    ],
  },
  {
    title: "Sổ sách",
    items: [
      { to: "/network", chapter: "Thủy đồ", label: "Mạng & lưu vực", icon: "waves" },
      { to: "/scenarios", chapter: "Chiếu lệnh", label: "Kịch bản", icon: "scroll" },
      { to: "/runs", chapter: "Sử ký", label: "Lượt mô phỏng", icon: "book" },
      { to: "/analysis", chapter: "Quân cơ", label: "Phân tích", icon: "scales" },
    ],
  },
];
const ADMIN: Chapter = { to: "/admin/users", chapter: "Lại bộ", label: "Quản trị người dùng", icon: "people" };

function chapterOf(path: string): Chapter | undefined {
  const all = [...GROUPS.flatMap((g) => g.items), ADMIN];
  return all.filter((c) => (c.to === "/" ? path === "/" : path === c.to || path.startsWith(`${c.to}/`))).sort((a, b) => b.to.length - a.to.length)[0];
}

export function AppShell() {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);
  const [logoutError, setLogoutError] = useState("");
  const health = useHealthQuery();
  const location = useLocation();
  const progressRef = useRef<HTMLDivElement>(null);
  const sidebarRef = useRef<HTMLElement>(null);
  const stateDotRef = useRef<HTMLSpanElement>(null);
  const dispatch = useDispatch();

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

  const current = chapterOf(location.pathname);
  const link = (item: Chapter) => (
    <NavLink key={item.to} to={item.to} end={item.end ?? false} className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`} onClick={() => setMenuOpen(false)}>
      <ChapterIcon name={item.icon} />
      <span className="nav-copy">
        <b>{item.chapter}</b>
        <small>{item.label}</small>
      </span>
    </NavLink>
  );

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
          <span className="brand-mark"><DrumSun size={40} /></span>
          <div>
            <strong>Hanoi City OS</strong>
            <span>Sa bàn Thăng Long</span>
          </div>
        </div>
        <nav className="side-nav" aria-label="Điều hướng chính">
          {GROUPS.map((group) => (
            <div className="nav-group" key={group.title} role="group" aria-label={group.title}>
              <div className="sidebar-label" aria-hidden="true">{group.title}</div>
              {group.items.map(link)}
            </div>
          ))}
          {user.role === "admin" && <div className="nav-group">{link(ADMIN)}</div>}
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
            <span>{current?.chapter ?? "Hanoi City OS"}</span>
            {current && <span className="breadcrumb-divider">/</span>}
            {current && <span>{current.label}</span>}
          </div>
          <ThemeToggle />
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
        <main className="page-content">
          {logoutError && <Notice tone="error">{logoutError}</Notice>}
          {user.role === "viewer" && (
            <Notice tone="warning">
              Tài khoản của bạn đang ở chế độ chỉ xem. Nhờ quản trị viên cấp vai trò analyst để tạo và chạy kịch bản.
            </Notice>
          )}
          <Outlet />
        </main>
        <footer className="page-footer">
          <span>Hanoi City OS · môi trường mô phỏng cục bộ</span>
          <span>Dữ liệu tổng hợp · mô hình chưa hiệu chỉnh, chưa kiểm định</span>
        </footer>
      </div>
    </div>
  );
}
