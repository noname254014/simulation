import { Link } from "react-router";
import { PageHeading } from "../components/Ui";

export function NotFoundPage() {
  return (
    <div className="panel not-found">
      <div className="not-found-code">404</div>
      <PageHeading
        eyebrow="KHÔNG TÌM THẤY"
        title="Trang này chưa tồn tại"
        description="Đường dẫn có thể đã thay đổi hoặc bạn không có quyền truy cập."
        action={<Link className="button button-primary" to="/">Về tổng quan</Link>}
      />
    </div>
  );
}
