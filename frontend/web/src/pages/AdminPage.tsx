import { useState } from "react";
import {
  useAdminAuditQuery,
  useAdminUsersQuery,
  useSetUserRoleMutation,
  type AuditEventEntry,
} from "../api/api";
import type { UserRole } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { DataState, PageHeading } from "../components/Ui";
import { errorMessage } from "../lib/errors";

const roleLabels: Record<UserRole, string> = {
  viewer: "Viewer · chỉ xem",
  analyst: "Analyst · mô phỏng",
  admin: "Admin · quản trị",
};

/**
 * Accept both the serialized audit shape (actor/id) and the earlier populated
 * Mongoose shape (actorId/_id) so a frontend running against an older backend
 * branch still renders instead of showing blank rows.
 */
function normalizeAuditEvent(event: AuditEventEntry) {
  const actor =
    event.actor ??
    (typeof event.actorId === "object" && event.actorId !== null
      ? event.actorId
      : null);
  return {
    id: event.id ?? event._id ?? `${event.action}-${event.createdAt}`,
    action: event.action,
    actor,
    resourceType: event.resourceType,
    resourceId: event.resourceId ?? "",
    createdAt: event.createdAt,
  };
}

export function AdminPage() {
  const { user: currentUser } = useAuth();
  const users = useAdminUsersQuery();
  const audit = useAdminAuditQuery(25);
  const auditEvents = (audit.data?.events ?? []).map(normalizeAuditEvent);
  const [setRole, roleState] = useSetUserRoleMutation();
  const [feedback, setFeedback] = useState("");

  async function changeRole(id: string, role: UserRole) {
    setFeedback("");
    try {
      await setRole({ id, role }).unwrap();
      setFeedback("Đã cập nhật vai trò người dùng.");
    } catch (error) {
      setFeedback(errorMessage(error));
    }
  }

  return (
    <>
      <PageHeading
        eyebrow="QUẢN TRỊ HỆ THỐNG"
        title="Quản trị người dùng"
        description="Phân quyền xem, tạo kịch bản và quản lý hệ thống. Tài khoản không thể tự nâng quyền."
      />
      {feedback && <div className={`notice ${feedback.startsWith("Đã") ? "notice-success" : "notice-error"}`}>{feedback}</div>}
      <section className="panel table-panel">
        <div className="panel-heading">
          <div><div className="eyebrow">MONGODB · USERS</div><h2>Tài khoản</h2></div>
          <span className="status-tag">RBAC ACTIVE</span>
        </div>
        <DataState
          loading={users.isLoading}
          error={users.error ? errorMessage(users.error) : undefined}
          retry={() => void users.refetch()}
        >
          <div className="table-scroll">
            <table>
              <thead><tr><th>Người dùng</th><th>Email</th><th>Ngày tạo</th><th>Vai trò</th></tr></thead>
              <tbody>
                {(users.data?.users ?? []).map((item) => (
                  <tr key={item.id}>
                    <td><div className="user-table-name"><span className="avatar avatar-small">{item.name.slice(0, 1).toUpperCase()}</span><strong>{item.name}{item.id === currentUser?.id && " (bạn)"}</strong></div></td>
                    <td>{item.email}</td>
                    <td>{new Date(item.createdAt).toLocaleDateString("vi-VN")}</td>
                    <td>
                      <select
                        aria-label={`Vai trò của ${item.name}`}
                        value={item.role}
                        disabled={roleState.isLoading || item.id === currentUser?.id}
                        onChange={(event) => void changeRole(item.id, event.target.value as UserRole)}
                      >
                        {Object.entries(roleLabels).map(([role, label]) => (
                          <option value={role} key={role}>{label}</option>
                        ))}
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </DataState>
      </section>
      <section className="panel table-panel">
        <div className="panel-heading">
          <div>
            <div className="eyebrow">MONGODB · AUDIT</div>
            <h2>Nhật ký kiểm toán</h2>
          </div>
          <button
            className="button button-small button-outline"
            onClick={() => void audit.refetch()}
            disabled={audit.isFetching}
          >
            {audit.isFetching ? "Đang tải…" : "Làm mới"}
          </button>
        </div>
        <DataState
          loading={audit.isLoading}
          error={audit.error ? errorMessage(audit.error) : undefined}
          retry={() => void audit.refetch()}
        >
          {auditEvents.length ? (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Thời điểm</th>
                    <th>Hành động</th>
                    <th>Người thực hiện</th>
                    <th>Tài nguyên</th>
                  </tr>
                </thead>
                <tbody>
                  {auditEvents.map((event) => (
                    <tr key={event.id}>
                      <td>{new Date(event.createdAt).toLocaleString("vi-VN")}</td>
                      <td><span className="mono">{event.action}</span></td>
                      <td>
                        {event.actor ? (
                          <>
                            <strong>{event.actor.name}</strong>
                            <br />
                            <small>{event.actor.email} · {event.actor.role}</small>
                          </>
                        ) : (
                          "—"
                        )}
                      </td>
                      <td>
                        <span className="mono">{event.resourceType}</span> ·{" "}
                        {event.resourceId.slice(-8)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="muted-copy">
              Chưa có sự kiện kiểm toán. Tạo kịch bản, chạy mô phỏng hoặc đổi vai
              trò sẽ ghi một sự kiện tại đây.
            </p>
          )}
          {audit.data &&
            typeof audit.data.count === "number" &&
            audit.data.count > auditEvents.length && (
              <p className="muted-copy">
                Đang hiển thị {auditEvents.length}/{audit.data.count} sự kiện gần
                nhất.
              </p>
            )}
        </DataState>
      </section>
      <div className="split-grid admin-notes">
        <div className="panel">
          <div className="eyebrow">VIEWER</div>
          <h3>Chỉ xem dữ liệu</h3>
          <p className="muted-copy">Xem mạng, kịch bản và kết quả được phân quyền; không tạo hay chạy mô phỏng.</p>
        </div>
        <div className="panel">
          <div className="eyebrow">ANALYST</div>
          <h3>Tạo & chạy mô hình</h3>
          <p className="muted-copy">Quyền mặc định khi đăng ký. Chỉ xem kịch bản và lượt chạy thuộc tài khoản.</p>
        </div>
        <div className="panel">
          <div className="eyebrow">ADMIN</div>
          <h3>Quản trị hệ thống</h3>
          <p className="muted-copy">Quản lý vai trò và xem dữ liệu trên toàn hệ thống. Cấp admin qua lệnh seed riêng.</p>
        </div>
      </div>
    </>
  );
}
