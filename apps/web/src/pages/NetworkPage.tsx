import { useBasinQuery, useNetworkQuery } from "../api/api";
import { DataState, PageHeading } from "../components/Ui";
import { errorMessage } from "../lib/errors";

export function NetworkPage() {
  const network = useNetworkQuery();
  const basin = useBasinQuery();
  const networkData = network.data;
  const basinData = basin.data;
  const error = network.error || basin.error;

  return (
    <>
      <PageHeading
        eyebrow="DỮ LIỆU MÔ HÌNH"
        title="Mạng & lưu vực"
        description="Cấu trúc mạng, thông số đường và lưu vực đang được dùng bởi lõi mô phỏng."
      />
      <DataState
        loading={network.isLoading || basin.isLoading}
        error={error ? errorMessage(error) : undefined}
        retry={() => {
          void network.refetch();
          void basin.refetch();
        }}
      >
        {networkData && basinData && (
          <>
            <div className="notice notice-warning">
              Dữ liệu demo tổng hợp, chưa định vị địa lý hoặc hiệu chuẩn. Không dùng để đưa ra quyết định vận hành.
            </div>
            <div className="split-grid">
              <section className="panel">
                <div className="panel-heading">
                  <div><div className="eyebrow">CTM · MẠNG ĐƯỜNG</div><h2>Hành lang giao thông</h2></div>
                  <span className="status-tag">SYNTHETIC</span>
                </div>
                <div className="network-chain">
                  {(networkData.links ?? []).map((link, index) => (
                    <article className="link-card" key={link.id}>
                      <div className="link-index">CẠNH {String(index + 1).padStart(2, "0")}</div>
                      <strong>{link.name}</strong>
                      <span className="link-id">{link.id}</span>
                      <div className="link-stats">
                        <span>{link.length_m} m</span>
                        <span>{link.lanes} làn</span>
                        <span>{link.capacity_pcu_per_hour_per_lane} PCU/h/làn</span>
                      </div>
                    </article>
                  ))}
                </div>
                <div className="dataset-foot">
                  <span>Dataset: {networkData.dataset_id}</span>
                  <span>SHA-256: {networkData.dataset_sha256?.slice(0, 16)}…</span>
                </div>
              </section>
              <section className="panel">
                <div className="panel-heading">
                  <div><div className="eyebrow">HYD · FLOOD-LITE</div><h2>Lưu vực D8</h2></div>
                  <span className="status-tag status-amber">3 Ô</span>
                </div>
                <div className="basin-map">
                  {(basinData.cells ?? []).map((cell, index) => (
                    <div className="basin-cell" key={cell.id}>
                      <span className={`basin-water water-${index + 1}`} />
                      <strong>{cell.id}</strong>
                      <small>{cell.area_m2.toLocaleString("vi-VN")} m²</small>
                      {index < (basinData.cells?.length ?? 0) - 1 && <span className="basin-arrow">↓</span>}
                    </div>
                  ))}
                </div>
                <p className="muted-copy">
                  Dòng chảy được tính theo chuỗi ô tổng hợp. Độ sâu là độ sâu trung bình ô, không phải mực nước đường phố.
                </p>
              </section>
            </div>
          </>
        )}
      </DataState>
    </>
  );
}
