import { HanoiLiveViewer } from "../components/HanoiLiveViewer";
import { PageHeading } from "../components/Ui";

export function HanoiLivePage() {
  return (
    <>
      <PageHeading
        eyebrow="Thành phố"
        title="Hà Nội sống — vận hành, kịch bản, mạng nơ-ron & AI"
        description="Thành phố 3D tự vận hành (người chọn nhà và phương tiện, xe dừng đèn, metro chạy). Chỉnh thông số trước mô phỏng, chạy kịch bản thiên tai / sự cố có vật lý, để mạng nơ-ron điều phối ngầm và hỏi AI ngoài ở chế độ nâng cao."
      />
      <HanoiLiveViewer />
    </>
  );
}
