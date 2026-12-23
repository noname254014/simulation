import { HanoiCityViewer } from "../components/HanoiCityViewer";
import { PageHeading } from "../components/Ui";

export function HanoiCityPage() {
  return (
    <>
      <PageHeading
        eyebrow="Thành phố"
        title="Hà Nội 3D — vận hành & kịch bản"
        description="Xe, metro, người đi bộ, đèn giao thông và thời tiết được phát lại từ kết quả solver (CTM mạng đường + ASG + metro + trường ngập PROXY). Chọn kịch bản để xem mưa lớn, bão, mất điện, sông tràn, sự cố…"
      />
      <HanoiCityViewer />
    </>
  );
}
