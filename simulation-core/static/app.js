const form = document.querySelector("#scenario-form");
const runButton = document.querySelector("#run-button");
const replayButton = document.querySelector("#replay-button");
const downloadButton = document.querySelector("#download-report");
const signOutButton = document.querySelector("#sign-out");
const formError = document.querySelector("#form-error");
const replayStatus = document.querySelector("#replay-status");
const reductionInput = document.querySelector("#reduction");
const reductionValue = document.querySelector("#reduction-value");
const rainfallProfileInput = document.querySelector("#rainfall-profile");
const idfFields = document.querySelector("#idf-fields");
const cityCanvas = document.querySelector("#city-model-canvas");
const cityStage = document.querySelector("#city-model-stage");
const cityFileInput = document.querySelector("#city-model-file");
const cityModelStatus = document.querySelector("#city-model-status");
const cityModelProgress = document.querySelector("#city-model-progress");
const cityModelViewStatus = document.querySelector("#city-model-view-status");
const cityCameraReset = document.querySelector("#city-camera-reset");
const cityPlaybackToggle = document.querySelector("#city-playback-toggle");
const cityPlaybackTime = document.querySelector("#city-playback-time");
const cityPlaybackState = document.querySelector("#city-playback-state");
const numberFormatter = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 });
const depthFormatter = new Intl.NumberFormat("vi-VN", { maximumSignificantDigits: 3 });
let lastRequest = null;
let lastResult = null;
let cityRenderer = null;
let cityMeshInfo = null;
let cityPlaybackResult = null;
let cityPlaybackIndex = 0;
let cityPlaybackTimer = null;
let cityPlaybackLoad = 0;
const workspaceNavLinks = [...document.querySelectorAll(".workspace-nav-link")];

function syncWorkspaceNavigation() {
  const activeHref = window.location.hash || "#simulation";
  for (const link of workspaceNavLinks) {
    if (link.getAttribute("href") === activeHref) {
      link.setAttribute("aria-current", "location");
    } else {
      link.removeAttribute("aria-current");
    }
  }
}

window.addEventListener("hashchange", syncWorkspaceNavigation);
syncWorkspaceNavigation();

reductionInput.addEventListener("input", () => {
  reductionValue.value = `${reductionInput.value}%`;
});

rainfallProfileInput.addEventListener("change", updateRainfallProfileControls);
updateRainfallProfileControls();

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  await runSimulation(readForm());
});

replayButton.addEventListener("click", async () => {
  if (lastRequest) {
    await runSimulation(lastRequest, true);
  }
});

downloadButton.addEventListener("click", () => {
  if (!lastResult) return;
  const blob = new Blob([JSON.stringify(lastResult, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `hcos-run-${lastResult.baseline.run_id}.json`;
  link.click();
  URL.revokeObjectURL(url);
});

signOutButton.addEventListener("click", async () => {
  signOutButton.disabled = true;
  try {
    const response = await fetch("/api/v1/auth/logout", {
      method: "POST",
      credentials: "same-origin",
    });
    if (!response.ok) {
      const payload = await response.json();
      throw new Error(payload.detail || `Đăng xuất thất bại (${response.status}).`);
    }
    window.location.replace("/login");
  } catch (error) {
    signOutButton.disabled = false;
    formError.textContent = error instanceof Error ? error.message : "Không thể đăng xuất.";
    formError.hidden = false;
  }
});

function readForm() {
  const formData = new FormData(form);
  const request = {
    seed: Number(formData.get("seed")),
    duration_minutes: Number(formData.get("duration_minutes")),
    demand_pcu_per_hour: Number(formData.get("demand_pcu_per_hour")),
    closed_link_id: formData.get("closed_link_id") || null,
    demand_reduction_percent: Number(formData.get("demand_reduction_percent")),
    rainfall_intensity_mm_per_hour: Number(formData.get("rainfall_intensity_mm_per_hour")),
    curve_number: Number(formData.get("curve_number")),
    rainfall_profile: formData.get("rainfall_profile"),
    couple_flood_to_traffic: document.querySelector("#couple-flood").checked,
    edge_depth_mode: formData.get("edge_depth_mode"),
    enable_pumps: document.querySelector("#enable-pumps").checked,
  };
  if (request.rainfall_profile === "idf_alternating_block") {
    request.idf_parameters = {
      a: Number(document.querySelector("#idf-a").value),
      b: Number(document.querySelector("#idf-b").value),
      c: Number(document.querySelector("#idf-c").value),
      block_minutes: Number(document.querySelector("#idf-block").value),
    };
  }
  return request;
}

function updateRainfallProfileControls() {
  const usesIdf = rainfallProfileInput.value === "idf_alternating_block";
  idfFields.hidden = !usesIdf;
  document.querySelector("#rainfall-profile-help").textContent = usesIdf
    ? "IDF tạo trận mưa khối luân phiên; cường độ mưa đồng nhất phía trên không dùng trong chế độ này."
    : "Mưa đồng nhất giữ cường độ ở trường bên trên trong toàn lượt chạy.";
}

async function runSimulation(request, isReplay = false) {
  setBusy(true);
  pauseCityPlayback();
  cityPlaybackState.textContent = "Đang tính trên server";
  formError.hidden = true;
  replayStatus.textContent = isReplay ? "Đang chạy lại với cùng đầu vào…" : "";
  try {
    const response = await fetch("/api/v1/simulations", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
    });
    const payload = await response.json();
    if (!response.ok) {
      throw new Error(payload.detail || `Yêu cầu thất bại (${response.status}).`);
    }
    lastRequest = { ...request };
    lastResult = payload;
    renderResults(payload);
    if (isReplay) {
      const previousHash = document.querySelector("#output-hash").dataset.previousHash;
      const currentHash = payload.baseline.output_sha256;
      const matches = previousHash === currentHash;
      replayStatus.textContent = matches
        ? "REPLAY PASS · Output SHA-256 trùng khớp."
        : "REPLAY FAILED · Output hash thay đổi với cùng bộ đầu vào.";
      replayStatus.classList.toggle("replay-failed", !matches);
    } else {
      document.querySelector("#output-hash").dataset.previousHash =
        payload.baseline.output_sha256;
      replayStatus.textContent = "";
      replayStatus.classList.remove("replay-failed");
    }
  } catch (error) {
    formError.textContent = error instanceof Error ? error.message : "Không thể chạy mô phỏng.";
    formError.hidden = false;
    cityPlaybackState.textContent = lastResult
      ? "Giữ kết quả lượt trước"
      : "API chưa trả kết quả";
    if (isReplay) {
      replayStatus.textContent = "REPLAY ERROR · Không thể xác minh lượt chạy.";
      replayStatus.classList.add("replay-failed");
    }
  } finally {
    setBusy(false);
  }
}

function setBusy(isBusy) {
  runButton.disabled = isBusy;
  runButton.innerHTML = isBusy
    ? '<span aria-hidden="true">◌</span> Đang mô phỏng…'
    : '<span aria-hidden="true">▶</span> Chạy mô phỏng';
  replayButton.disabled = isBusy || !lastRequest;
  downloadButton.disabled = isBusy || !lastResult;
}

function renderResults(result) {
  const baseline = result.baseline;
  const alternative = result.alternative;
  document.querySelector("#empty-state").hidden = true;
  document.querySelector("#results").hidden = false;
  document.querySelector("#run-meta").textContent =
    `RUN ${baseline.run_id} · ${result.scenario.duration_minutes} MIN`;
  document.querySelector("#run-id").textContent = baseline.run_id;
  document.querySelector("#output-hash").textContent = baseline.output_sha256;
  document.querySelector("#dataset-hash").textContent = baseline.manifest.dataset_sha256;
  downloadButton.disabled = false;
  replayButton.disabled = false;
  renderKpis(baseline, alternative);
  renderLinks(baseline, alternative);
  renderHydrology(result.flood_lite, result.impact);
  drawTrafficChart(baseline.series, alternative?.series || null);
  resetCityPlayback(result);
}

function renderHydrology(flood, impact) {
  document.querySelector("#flood-caveat").textContent = impact
    ? "Lưu vực 3 ô tổng hợp; độ sâu proxy được ghép vào năng lực đường theo tham số của kịch bản, nhưng ánh xạ ô–đường chưa hiệu chuẩn và không đại diện vị trí ngập Hà Nội."
    : "Lưu vực 3 ô tổng hợp, độc lập với sơ đồ đường; độ sâu là proxy trung bình ô, không phải dự báo ngập Hà Nội và chưa ghép vào năng lực giao thông.";
  const metrics = [
    { label: "Tổng mưa", value: flood.total_rainfall_mm, unit: "mm" },
    { label: "Runoff tích lũy", value: flood.cumulative_runoff_volume_m3, unit: "m³" },
    { label: "Độ sâu đỉnh", value: depthFormatter.format(flood.max_depth_m), unit: "m", formatted: true },
    { label: "Thoát cống gộp", value: flood.cumulative_drainage_volume_m3, unit: "m³" },
    { label: "Dòng ra biên", value: flood.cumulative_boundary_outflow_m3, unit: "m³" },
  ];
  const grid = document.querySelector("#hydro-kpi-grid");
  grid.replaceChildren(...metrics.map((metric) => {
    const card = document.createElement("article");
    card.className = "hydro-kpi-card";
    const label = document.createElement("div");
    label.className = "kpi-label";
    label.textContent = metric.label;
    const value = document.createElement("div");
    value.className = "hydro-kpi-value";
    value.append(document.createTextNode(
      metric.formatted ? metric.value : numberFormatter.format(metric.value),
    ));
    const unit = document.createElement("span");
    unit.className = "kpi-unit";
    unit.textContent = metric.unit;
    value.append(unit);
    card.append(label, value);
    return card;
  }));

  const cellIds = Object.keys(flood.peak_depths_by_cell_m);
  const finalDepths = flood.series.at(-1)?.depths_m || [];
  const table = document.querySelector("#hydro-table");
  table.replaceChildren(...cellIds.map((cellId, index) => {
    const row = document.createElement("tr");
    const name = document.createElement("td");
    name.textContent = cellId.toUpperCase();
    const peak = document.createElement("td");
    peak.textContent = depthFormatter.format(flood.peak_depths_by_cell_m[cellId]);
    const final = document.createElement("td");
    final.textContent = depthFormatter.format(finalDepths[index] || 0);
    row.append(name, peak, final);
    return row;
  }));
  document.querySelector("#hydro-validity").textContent =
    `${flood.validity.message} Sai số cân bằng thể tích: ${flood.mass_balance_error_m3.toExponential(2)} m³.`;
  drawWaterChart(flood.series);
}

function renderKpis(baseline, alternative) {
  const baseMetrics = baseline.metrics;
  const altMetrics = alternative?.metrics;
  const items = [
    {
      label: "Tổng thời gian hệ thống",
      value: baseMetrics.total_system_time_pcu_hours,
      unit: "PCU·h",
      delta: altMetrics ? deltaText(baseMetrics.total_system_time_pcu_hours, altMetrics.total_system_time_pcu_hours) : "Cơ sở",
    },
    {
      label: "Độ trễ ước tính",
      value: baseMetrics.delay_pcu_hours,
      unit: "PCU·h",
      delta: altMetrics ? deltaText(baseMetrics.delay_pcu_hours, altMetrics.delay_pcu_hours) : "Cơ sở",
    },
    {
      label: "Tốc độ trung bình",
      value: baseMetrics.average_speed_kmh,
      unit: "km/h",
      delta: altMetrics ? `${formatSigned(altMetrics.average_speed_kmh - baseMetrics.average_speed_kmh)} km/h` : "Cơ sở",
    },
    {
      label: "Chiều dài đang ùn tắc",
      value: baseMetrics.congested_length_m / 1000,
      unit: "km",
      delta: altMetrics ? `${formatSigned((altMetrics.congested_length_m - baseMetrics.congested_length_m) / 1000)} km` : "Cơ sở",
    },
  ];
  const grid = document.querySelector("#kpi-grid");
  grid.replaceChildren(...items.map((item) => {
    const card = document.createElement("article");
    card.className = "kpi-card";
    const label = document.createElement("div");
    label.className = "kpi-label";
    label.textContent = item.label;
    const value = document.createElement("div");
    value.className = "kpi-value";
    value.append(document.createTextNode(numberFormatter.format(item.value)));
    const unit = document.createElement("span");
    unit.className = "kpi-unit";
    unit.textContent = item.unit;
    value.append(unit);
    const delta = document.createElement("div");
    delta.className = "kpi-delta";
    delta.textContent = item.delta;
    card.append(label, value, delta);
    return card;
  }));
}

function renderLinks(baseline, alternative) {
  const table = document.querySelector("#link-table");
  table.replaceChildren(...baseline.links.map((link, index) => {
    const alternativeLink = alternative?.links[index];
    const row = document.createElement("tr");
    const name = document.createElement("td");
    name.textContent = link.name;
    const speed = document.createElement("td");
    speed.textContent = `${numberFormatter.format(link.average_speed_kmh)} km/h`;
    const congestion = document.createElement("td");
    congestion.textContent = `${numberFormatter.format(link.congested_length_m)} m`;
    const status = document.createElement("td");
    const pill = document.createElement("span");
    pill.className = `status-pill${link.closed ? " closed" : link.congested_length_m ? " congested" : ""}`;
    pill.textContent = link.closed ? "Đóng" : link.congested_length_m ? "Ùn tắc" : "Thông thoáng";
    status.append(pill);
    if (alternativeLink && !link.closed) {
      status.append(document.createTextNode(` · PA ${numberFormatter.format(alternativeLink.average_speed_kmh)} km/h`));
    }
    row.append(name, speed, congestion, status);
    return row;
  }));
}

function drawTrafficChart(baseline, alternative) {
  const canvas = document.querySelector("#traffic-chart");
  const context = canvas.getContext("2d");
  const ratio = window.devicePixelRatio || 1;
  const width = canvas.clientWidth;
  const height = 210;
  canvas.width = width * ratio;
  canvas.height = height * ratio;
  context.scale(ratio, ratio);
  context.clearRect(0, 0, width, height);

  const values = [...baseline, ...(alternative || [])].map((point) => point.vehicles_in_network);
  const maxValue = Math.max(10, ...values);
  const left = 42;
  const right = width - 9;
  const top = 13;
  const bottom = height - 27;
  context.font = '10px "DM Mono", monospace';
  context.textAlign = "right";
  context.fillStyle = "#94a0aa";
  for (let tick = 0; tick <= 4; tick += 1) {
    const y = top + ((bottom - top) * tick) / 4;
    const value = maxValue * (1 - tick / 4);
    context.strokeStyle = "#edf1f2";
    context.beginPath();
    context.moveTo(left, y);
    context.lineTo(right, y);
    context.stroke();
    context.fillText(depthFormatter.format(value), left - 7, y + 3);
  }

  drawSeries(context, baseline, "#167f78", left, right, top, bottom, maxValue);
  if (alternative) {
    drawSeries(context, alternative, "#e3a04d", left, right, top, bottom, maxValue);
  }
  context.textAlign = "left";
  context.fillStyle = "#94a0aa";
  context.fillText("0", left, height - 5);
  context.textAlign = "right";
  context.fillText(`${numberFormatter.format(baseline.at(-1)?.minute || 0)} phút`, right, height - 5);
}

function drawWaterChart(series) {
  const canvas = document.querySelector("#water-chart");
  const context = canvas.getContext("2d");
  const ratio = window.devicePixelRatio || 1;
  const width = canvas.clientWidth;
  const height = 210;
  canvas.width = width * ratio;
  canvas.height = height * ratio;
  context.scale(ratio, ratio);
  context.clearRect(0, 0, width, height);

  const maxDepth = Math.max(0.01, ...series.flatMap((point) => point.depths_m));
  const left = 42;
  const right = width - 9;
  const top = 13;
  const bottom = height - 27;
  context.font = '10px "DM Mono", monospace';
  context.textAlign = "right";
  context.fillStyle = "#94a0aa";
  for (let tick = 0; tick <= 4; tick += 1) {
    const y = top + ((bottom - top) * tick) / 4;
    const value = maxDepth * (1 - tick / 4);
    context.strokeStyle = "#edf1f2";
    context.beginPath();
    context.moveTo(left, y);
    context.lineTo(right, y);
    context.stroke();
    context.fillText(numberFormatter.format(value), left - 7, y + 3);
  }
  const colors = ["#397e73", "#719bcb", "#d39250"];
  for (let cellIndex = 0; cellIndex < 3; cellIndex += 1) {
    context.beginPath();
    series.forEach((point, index) => {
      const x = left + ((right - left) * index) / Math.max(1, series.length - 1);
      const y = bottom - (point.depths_m[cellIndex] / maxDepth) * (bottom - top);
      if (index === 0) context.moveTo(x, y);
      else context.lineTo(x, y);
    });
    context.strokeStyle = colors[cellIndex];
    context.lineWidth = 2;
    context.stroke();
  }
  context.textAlign = "left";
  context.fillStyle = "#94a0aa";
  context.fillText("0", left, height - 5);
  context.textAlign = "right";
  context.fillText(`${numberFormatter.format(series.at(-1)?.minute || 0)} phút`, right, height - 5);
}

function drawSeries(context, series, color, left, right, top, bottom, maxValue) {
  if (!series.length) return;
  context.beginPath();
  series.forEach((point, index) => {
    const x = left + ((right - left) * index) / Math.max(1, series.length - 1);
    const y = bottom - (point.vehicles_in_network / maxValue) * (bottom - top);
    if (index === 0) context.moveTo(x, y);
    else context.lineTo(x, y);
  });
  context.strokeStyle = color;
  context.lineWidth = 2;
  context.stroke();
}

function initializeCityViewer() {
  const gl = cityCanvas.getContext("webgl", { antialias: true, alpha: false })
    || cityCanvas.getContext("experimental-webgl");
  if (!gl) {
    cityModelStatus.textContent = "Trình duyệt hoặc GPU hiện không hỗ trợ WebGL.";
    cityModelStatus.classList.add("is-error");
    cityModelViewStatus.textContent = "WebGL không khả dụng";
    return;
  }

  try {
    const vertexShader = compileCityShader(gl, gl.VERTEX_SHADER, `
      attribute vec3 aPosition;
      attribute vec3 aNormal;
      uniform mat4 uProjection;
      uniform mat4 uModelView;
      uniform vec3 uCenter;
      uniform float uScale;
      uniform float uVerticalScale;
      uniform vec2 uHeightBounds;
      varying vec3 vNormal;
      varying float vElevation;
      void main() {
        vec3 localPosition = vec3(
          aPosition.x - uCenter.x,
          (aPosition.z - uCenter.z) * uVerticalScale,
          aPosition.y - uCenter.y
        ) * uScale;
        vec3 localNormal = vec3(aNormal.x, aNormal.z, aNormal.y);
        vNormal = normalize((uModelView * vec4(localNormal, 0.0)).xyz);
        vElevation = clamp(
          (aPosition.z - uHeightBounds.x) / max(0.001, uHeightBounds.y - uHeightBounds.x),
          0.0,
          1.0
        );
        gl_Position = uProjection * uModelView * vec4(localPosition, 1.0);
      }
    `);
    const fragmentShader = compileCityShader(gl, gl.FRAGMENT_SHADER, `
      precision mediump float;
      uniform float uLoad;
      varying vec3 vNormal;
      varying float vElevation;
      void main() {
        vec3 freeColor = vec3(0.34, 0.66, 0.47);
        vec3 warningColor = vec3(0.83, 0.62, 0.32);
        vec3 busyColor = vec3(0.79, 0.34, 0.28);
        vec3 signalColor = mix(freeColor, warningColor, smoothstep(0.12, 0.62, uLoad));
        signalColor = mix(signalColor, busyColor, smoothstep(0.58, 1.0, uLoad));
        vec3 reliefColor = mix(signalColor * 0.83, signalColor * 1.08, vElevation);
        float light = 0.48 + 0.52 * max(
          dot(normalize(vNormal), normalize(vec3(-0.45, 0.82, 0.56))),
          0.0
        );
        gl_FragColor = vec4(reliefColor * light, 1.0);
      }
    `);
    const program = gl.createProgram();
    if (!program) throw new Error("Không thể tạo WebGL program.");
    gl.attachShader(program, vertexShader);
    gl.attachShader(program, fragmentShader);
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
      throw new Error(`Không thể liên kết WebGL program: ${gl.getProgramInfoLog(program)}`);
    }

    const positionBuffer = gl.createBuffer();
    const normalBuffer = gl.createBuffer();
    if (!positionBuffer || !normalBuffer) throw new Error("Không thể cấp bộ đệm hình học cho GPU.");
    cityRenderer = {
      gl,
      program,
      positionBuffer,
      normalBuffer,
      attributes: {
        position: gl.getAttribLocation(program, "aPosition"),
        normal: gl.getAttribLocation(program, "aNormal"),
      },
      uniforms: {
        projection: gl.getUniformLocation(program, "uProjection"),
        modelView: gl.getUniformLocation(program, "uModelView"),
        center: gl.getUniformLocation(program, "uCenter"),
        scale: gl.getUniformLocation(program, "uScale"),
        verticalScale: gl.getUniformLocation(program, "uVerticalScale"),
        heightBounds: gl.getUniformLocation(program, "uHeightBounds"),
        load: gl.getUniformLocation(program, "uLoad"),
      },
      vertexCount: 0,
      rotationX: 0.78,
      rotationY: 0.3,
      zoom: 3.8,
      pointer: null,
      frameCount: 0,
      lastFpsTime: performance.now(),
    };

    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LEQUAL);
    cityModelStatus.textContent = "WebGL sẵn sàng. Chọn tệp mô hình để bắt đầu.";
    cityModelViewStatus.textContent = "WebGL sẵn sàng · chưa nạp mô hình";
    requestAnimationFrame(drawCityFrame);
    void loadDefaultCityModel();
  } catch (error) {
    cityModelStatus.textContent = error instanceof Error ? error.message : "Không thể khởi tạo WebGL.";
    cityModelStatus.classList.add("is-error");
    cityModelViewStatus.textContent = "Không khởi tạo được WebGL";
  }

  cityFileInput.addEventListener("change", () => {
    const file = cityFileInput.files?.[0];
    if (file) void loadCityModel(file);
    cityFileInput.value = "";
  });
  cityCameraReset.addEventListener("click", resetCityCamera);
  cityPlaybackToggle.addEventListener("click", () => {
    if (cityPlaybackTimer) pauseCityPlayback();
    else startCityPlayback();
  });
  cityPlaybackTime.addEventListener("input", () => {
    pauseCityPlayback();
    setCityPlaybackFrame(Number(cityPlaybackTime.value));
    if (cityPlaybackResult) cityPlaybackState.textContent = "Tạm dừng";
  });

  cityStage.addEventListener("dragover", (event) => {
    event.preventDefault();
    cityStage.classList.add("is-dragover");
  });
  cityStage.addEventListener("dragleave", (event) => {
    if (!cityStage.contains(event.relatedTarget)) cityStage.classList.remove("is-dragover");
  });
  cityStage.addEventListener("drop", (event) => {
    event.preventDefault();
    cityStage.classList.remove("is-dragover");
    const file = event.dataTransfer?.files?.[0];
    if (file) void loadCityModel(file);
  });

  cityCanvas.addEventListener("pointerdown", (event) => {
    if (!cityRenderer) return;
    cityRenderer.pointer = { id: event.pointerId, x: event.clientX, y: event.clientY };
    cityCanvas.setPointerCapture(event.pointerId);
  });
  cityCanvas.addEventListener("pointermove", (event) => {
    if (!cityRenderer?.pointer || cityRenderer.pointer.id !== event.pointerId) return;
    const deltaX = event.clientX - cityRenderer.pointer.x;
    const deltaY = event.clientY - cityRenderer.pointer.y;
    cityRenderer.pointer.x = event.clientX;
    cityRenderer.pointer.y = event.clientY;
    cityRenderer.rotationY += deltaX * 0.008;
    cityRenderer.rotationX = Math.max(-1.48, Math.min(1.48, cityRenderer.rotationX + deltaY * 0.008));
  });
  cityCanvas.addEventListener("pointerup", clearCityPointer);
  cityCanvas.addEventListener("pointercancel", clearCityPointer);
  cityCanvas.addEventListener("wheel", (event) => {
    if (!cityRenderer) return;
    event.preventDefault();
    cityRenderer.zoom = Math.max(2.1, Math.min(8, cityRenderer.zoom * Math.exp(event.deltaY * 0.001)));
  }, { passive: false });
  cityCanvas.addEventListener("keydown", (event) => {
    if (!cityRenderer) return;
    const step = 0.12;
    if (event.key === "ArrowLeft") cityRenderer.rotationY -= step;
    else if (event.key === "ArrowRight") cityRenderer.rotationY += step;
    else if (event.key === "ArrowUp") cityRenderer.rotationX = Math.max(-1.48, cityRenderer.rotationX - step);
    else if (event.key === "ArrowDown") cityRenderer.rotationX = Math.min(1.48, cityRenderer.rotationX + step);
    else if (event.key === "+" || event.key === "=") cityRenderer.zoom = Math.max(2.1, cityRenderer.zoom - 0.2);
    else if (event.key === "-") cityRenderer.zoom = Math.min(8, cityRenderer.zoom + 0.2);
    else return;
    event.preventDefault();
  });
  cityCanvas.addEventListener("webglcontextlost", (event) => {
    event.preventDefault();
    cityRenderer = null;
    cityModelStatus.textContent = "WebGL bị mất ngữ cảnh. Hãy tải lại trang để khôi phục bộ dựng hình.";
    cityModelStatus.classList.add("is-error");
  });
}

function compileCityShader(gl, type, source) {
  const shader = gl.createShader(type);
  if (!shader) throw new Error("Không thể tạo WebGL shader.");
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
    const message = gl.getShaderInfoLog(shader);
    gl.deleteShader(shader);
    throw new Error(`WebGL shader lỗi: ${message}`);
  }
  return shader;
}

function clearCityPointer(event) {
  if (cityRenderer?.pointer?.id === event.pointerId) cityRenderer.pointer = null;
}

function resetCityCamera() {
  if (!cityRenderer) return;
  cityRenderer.rotationX = 0.78;
  cityRenderer.rotationY = 0.3;
  cityRenderer.zoom = 3.8;
}

async function loadCityModel(file) {
  const extension = file.name.split(".").at(-1)?.toLowerCase();
  if (!["obj", "stl"].includes(extension)) {
    setCityModelStatus("Chỉ hỗ trợ mô hình .obj và .stl. Không tìm thấy tệp .std trong dữ liệu dự án.", true);
    return;
  }
  if (file.size === 0 || file.size > 300 * 1024 * 1024) {
    setCityModelStatus("Tệp rỗng hoặc vượt giới hạn 300 MB của viewer.", true);
    return;
  }
  if (!cityRenderer) {
    setCityModelStatus("WebGL chưa sẵn sàng; không thể dựng mô hình 3D.", true);
    return;
  }

  cityStage.setAttribute("aria-busy", "true");
  cityModelProgress.hidden = false;
  cityModelProgress.value = 0;
  setCityModelStatus(`Đang đọc ${file.name} (${formatFileSize(file.size)}) trong trình duyệt…`);
  try {
    const mesh = extension === "obj"
      ? await parseObjModel(file)
      : await parseStlModel(file);
    installCityMesh(mesh, file);
    cityModelProgress.value = 100;
  } catch (error) {
    setCityModelStatus(
      error instanceof Error ? error.message : "Không thể đọc mô hình.",
      true,
    );
    cityModelViewStatus.textContent = cityMeshInfo
      ? `${cityMeshInfo.format} · tệp mới không nạp được`
      : "Nạp mô hình thất bại";
  } finally {
    cityStage.removeAttribute("aria-busy");
    cityModelProgress.hidden = true;
  }
}

async function loadDefaultCityModel() {
  cityModelProgress.hidden = false;
  cityModelProgress.removeAttribute("value");
  setCityModelStatus("Đang tải mô hình Hà Nội từ thư mục data…");
  try {
    const response = await fetch("/api/v1/assets/hanoi-terrain.stl");
    if (!response.ok) {
      throw new Error(`Không tải được mô hình Hà Nội (${response.status}).`);
    }
    const blob = await response.blob();
    const file = new File([blob], "hanoi-terraprinter.com.stl", { type: "model/stl" });
    await loadCityModel(file);
  } catch (error) {
    setCityModelStatus(
      error instanceof Error ? error.message : "Không thể tải mô hình Hà Nội.",
      true,
    );
    cityModelViewStatus.textContent = "Không tải được mô hình mặc định";
  } finally {
    cityModelProgress.hidden = true;
  }
}

async function parseObjModel(file) {
  const vertices = createFloatBuilder();
  const sourceNormals = createFloatBuilder();
  const positions = createFloatBuilder();
  const normals = createFloatBuilder();
  const bounds = createEmptyBounds();
  let triangles = 0;

  await processTextFile(file, (line) => {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#")) return;
    if (/^v\s/.test(trimmed)) {
      const values = trimmed.split(/\s+/);
      const x = Number(values[1]);
      const y = Number(values[2]);
      const z = Number(values[3]);
      if (![x, y, z].every(Number.isFinite)) throw new Error("OBJ chứa một đỉnh không hợp lệ.");
      vertices.push3(x, y, z);
      includeBounds(bounds, x, y, z);
      return;
    }
    if (/^vn\s/.test(trimmed)) {
      const values = trimmed.split(/\s+/);
      const x = Number(values[1]);
      const y = Number(values[2]);
      const z = Number(values[3]);
      if (![x, y, z].every(Number.isFinite)) throw new Error("OBJ chứa một pháp tuyến không hợp lệ.");
      sourceNormals.push3(x, y, z);
      return;
    }
    if (!/^f\s/.test(trimmed)) return;

    const tokens = trimmed.split(/\s+/).slice(1);
    if (tokens.length < 3) throw new Error("OBJ chứa một mặt có ít hơn ba đỉnh.");
    const first = parseObjCorner(tokens[0], vertices.length / 3, sourceNormals.length / 3);
    for (let index = 1; index < tokens.length - 1; index += 1) {
      const second = parseObjCorner(tokens[index], vertices.length / 3, sourceNormals.length / 3);
      const third = parseObjCorner(tokens[index + 1], vertices.length / 3, sourceNormals.length / 3);
      const a = first.vertex * 3;
      const b = second.vertex * 3;
      const c = third.vertex * 3;
      const ax = vertices.values[a];
      const ay = vertices.values[a + 1];
      const az = vertices.values[a + 2];
      const bx = vertices.values[b];
      const by = vertices.values[b + 1];
      const bz = vertices.values[b + 2];
      const cx = vertices.values[c];
      const cy = vertices.values[c + 1];
      const cz = vertices.values[c + 2];
      const abx = bx - ax;
      const aby = by - ay;
      const abz = bz - az;
      const acx = cx - ax;
      const acy = cy - ay;
      const acz = cz - az;
      const nx = aby * acz - abz * acy;
      const ny = abz * acx - abx * acz;
      const nz = abx * acy - aby * acx;
      appendObjCorner(positions, normals, vertices, sourceNormals, first, nx, ny, nz);
      appendObjCorner(positions, normals, vertices, sourceNormals, second, nx, ny, nz);
      appendObjCorner(positions, normals, vertices, sourceNormals, third, nx, ny, nz);
      triangles += 1;
    }
  }, (bytesRead) => {
    cityModelProgress.value = Math.min(90, Math.round((bytesRead / file.size) * 90));
    cityModelStatus.textContent =
      `Đang phân tích OBJ ${formatFileSize(bytesRead)} / ${formatFileSize(file.size)}…`;
  });

  if (!triangles) throw new Error("OBJ không chứa mặt tam giác để hiển thị.");
  return {
    positions: positions.values.subarray(0, positions.length),
    normals: normals.values.subarray(0, normals.length),
    triangleCount: triangles,
    bounds,
  };
}

function parseObjCorner(token, vertexCount, normalCount) {
  const fields = token.split("/");
  const vertex = resolveObjIndex(fields[0], vertexCount, "đỉnh");
  const normal = fields[2] ? resolveObjIndex(fields[2], normalCount, "pháp tuyến") : -1;
  return { vertex, normal };
}

function resolveObjIndex(value, count, label) {
  const rawIndex = Number(value);
  if (!Number.isInteger(rawIndex) || rawIndex === 0) {
    throw new Error(`OBJ có chỉ số ${label} không hợp lệ.`);
  }
  const index = rawIndex > 0 ? rawIndex - 1 : count + rawIndex;
  if (index < 0 || index >= count) throw new Error(`OBJ tham chiếu ${label} chưa được khai báo.`);
  return index;
}

function appendObjCorner(positions, normals, vertices, sourceNormals, corner, nx, ny, nz) {
  const vertexOffset = corner.vertex * 3;
  positions.push3(
    vertices.values[vertexOffset],
    vertices.values[vertexOffset + 1],
    vertices.values[vertexOffset + 2],
  );
  if (corner.normal >= 0) {
    const normalOffset = corner.normal * 3;
    normals.push3(
      sourceNormals.values[normalOffset],
      sourceNormals.values[normalOffset + 1],
      sourceNormals.values[normalOffset + 2],
    );
  } else {
    normals.push3(nx, ny, nz);
  }
}

async function parseStlModel(file) {
  const header = await file.slice(0, 84).arrayBuffer();
  const headerView = new DataView(header);
  const declaredTriangles = header.byteLength >= 84 ? headerView.getUint32(80, true) : 0;
  const expectedSize = 84 + declaredTriangles * 50;
  if (declaredTriangles > 0 && expectedSize === file.size) {
    return parseBinaryStl(file, declaredTriangles);
  }
  return parseAsciiStl(file);
}

async function parseBinaryStl(file, triangleCount) {
  const buffer = await file.arrayBuffer();
  const view = new DataView(buffer);
  const positions = createFloatBuilder(triangleCount * 9);
  const normals = createFloatBuilder(triangleCount * 9);
  const bounds = createEmptyBounds();
  for (let triangle = 0; triangle < triangleCount; triangle += 1) {
    const offset = 84 + triangle * 50;
    const nx = view.getFloat32(offset, true);
    const ny = view.getFloat32(offset + 4, true);
    const nz = view.getFloat32(offset + 8, true);
    for (let vertex = 0; vertex < 3; vertex += 1) {
      const vertexOffset = offset + 12 + vertex * 12;
      const x = view.getFloat32(vertexOffset, true);
      const y = view.getFloat32(vertexOffset + 4, true);
      const z = view.getFloat32(vertexOffset + 8, true);
      if (![x, y, z, nx, ny, nz].every(Number.isFinite)) {
        throw new Error("STL nhị phân chứa tọa độ hoặc pháp tuyến không hợp lệ.");
      }
      positions.push3(x, y, z);
      normals.push3(nx, ny, nz);
      includeBounds(bounds, x, y, z);
    }
    if (triangle > 0 && triangle % 50000 === 0) {
      cityModelProgress.value = Math.min(95, Math.round((triangle / triangleCount) * 95));
      cityModelStatus.textContent =
        `Đang dựng STL: ${numberFormatter.format(triangle)} / ${numberFormatter.format(triangleCount)} mặt…`;
      await yieldToBrowser();
    }
  }
  return {
    positions: positions.values.subarray(0, positions.length),
    normals: normals.values.subarray(0, normals.length),
    triangleCount,
    bounds,
  };
}

async function parseAsciiStl(file) {
  const positions = createFloatBuilder();
  const normals = createFloatBuilder();
  const bounds = createEmptyBounds();
  let faceNormal = [0, 0, 1];
  let faceVertices = [];
  let triangleCount = 0;
  await processTextFile(file, (line) => {
    const trimmed = line.trim();
    if (trimmed.startsWith("facet normal ")) {
      const values = trimmed.split(/\s+/).slice(2, 5).map(Number);
      if (values.length !== 3 || !values.every(Number.isFinite)) {
        throw new Error("STL ASCII chứa pháp tuyến không hợp lệ.");
      }
      faceNormal = values;
      faceVertices = [];
      return;
    }
    if (!trimmed.startsWith("vertex ")) return;
    const values = trimmed.split(/\s+/).slice(1, 4).map(Number);
    if (values.length !== 3 || !values.every(Number.isFinite)) {
      throw new Error("STL ASCII chứa đỉnh không hợp lệ.");
    }
    faceVertices.push(values);
    if (faceVertices.length === 3) {
      for (const [x, y, z] of faceVertices) {
        positions.push3(x, y, z);
        normals.push3(faceNormal[0], faceNormal[1], faceNormal[2]);
        includeBounds(bounds, x, y, z);
      }
      triangleCount += 1;
      faceVertices = [];
    }
  }, (bytesRead) => {
    cityModelProgress.value = Math.min(90, Math.round((bytesRead / file.size) * 90));
    cityModelStatus.textContent =
      `Đang phân tích STL ASCII ${formatFileSize(bytesRead)} / ${formatFileSize(file.size)}…`;
  });
  if (!triangleCount) throw new Error("STL không chứa mặt tam giác hợp lệ.");
  return {
    positions: positions.values.subarray(0, positions.length),
    normals: normals.values.subarray(0, normals.length),
    triangleCount,
    bounds,
  };
}

async function processTextFile(file, processLine, onProgress) {
  if (!file.stream) throw new Error("Trình duyệt không hỗ trợ đọc tệp theo luồng.");
  const reader = file.stream().getReader();
  const decoder = new TextDecoder();
  let pending = "";
  let bytesRead = 0;
  let lastYield = 0;
  let lastProgressUpdate = 0;
  try {
    while (true) {
      const { value, done } = await reader.read();
      const decoded = decoder.decode(value, { stream: !done });
      const lines = (pending + decoded).split(/\r?\n/);
      pending = lines.pop() || "";
      for (const line of lines) processLine(line);
      if (value) bytesRead += value.byteLength;
      if (bytesRead - lastYield >= 2 * 1024 * 1024) {
        lastYield = bytesRead;
        if (bytesRead - lastProgressUpdate >= 8 * 1024 * 1024) {
          lastProgressUpdate = bytesRead;
          onProgress(bytesRead);
        }
        await yieldToBrowser();
      }
      if (done) break;
    }
    if (pending) processLine(pending);
    onProgress(file.size);
  } finally {
    reader.releaseLock();
  }
}

function createFloatBuilder(initialCapacity = 3 * 16384) {
  return {
    values: new Float32Array(initialCapacity),
    length: 0,
    push3(x, y, z) {
      if (this.length + 3 > this.values.length) {
        const capacity = Math.max(this.values.length * 2, this.length + 3);
        const expanded = new Float32Array(capacity);
        expanded.set(this.values);
        this.values = expanded;
      }
      this.values[this.length] = x;
      this.values[this.length + 1] = y;
      this.values[this.length + 2] = z;
      this.length += 3;
    },
  };
}

function createEmptyBounds() {
  return {
    minX: Infinity, minY: Infinity, minZ: Infinity,
    maxX: -Infinity, maxY: -Infinity, maxZ: -Infinity,
  };
}

function includeBounds(bounds, x, y, z) {
  bounds.minX = Math.min(bounds.minX, x);
  bounds.minY = Math.min(bounds.minY, y);
  bounds.minZ = Math.min(bounds.minZ, z);
  bounds.maxX = Math.max(bounds.maxX, x);
  bounds.maxY = Math.max(bounds.maxY, y);
  bounds.maxZ = Math.max(bounds.maxZ, z);
}

function installCityMesh(mesh, file) {
  const gl = cityRenderer.gl;
  gl.bindBuffer(gl.ARRAY_BUFFER, cityRenderer.positionBuffer);
  gl.bufferData(gl.ARRAY_BUFFER, mesh.positions, gl.STATIC_DRAW);
  gl.bindBuffer(gl.ARRAY_BUFFER, cityRenderer.normalBuffer);
  gl.bufferData(gl.ARRAY_BUFFER, mesh.normals, gl.STATIC_DRAW);
  const glError = gl.getError();
  if (glError !== gl.NO_ERROR) {
    throw new Error(`GPU không nhận được mô hình (WebGL error ${glError}).`);
  }

  cityRenderer.vertexCount = mesh.positions.length / 3;
  cityMeshInfo = {
    triangleCount: mesh.triangleCount,
    bounds: mesh.bounds,
    fileName: file.name,
    fileSize: file.size,
    format: file.name.split(".").at(-1).toUpperCase(),
  };
  cityStage.classList.add("has-model");
  cityCameraReset.disabled = false;
  cityModelViewStatus.textContent =
    `${cityMeshInfo.format} · ${numberFormatter.format(mesh.triangleCount)} mặt`;
  const largeFileHint = file.size > 80 * 1024 * 1024
    ? " OBJ lớn đã nạp; dùng STL nếu thiết bị thiếu bộ nhớ."
    : "";
  setCityModelStatus(
    `Đã nạp ${file.name} · ${numberFormatter.format(mesh.triangleCount)} tam giác · ${formatFileSize(file.size)}.${largeFileHint}`,
  );
  updateCityLoadChip();
}

function setCityModelStatus(message, isError = false) {
  cityModelStatus.textContent = message;
  cityModelStatus.classList.toggle("is-error", isError);
}

function formatFileSize(bytes) {
  if (bytes < 1000 * 1000) return `${numberFormatter.format(bytes / 1000)} KB`;
  return `${numberFormatter.format(bytes / 1_000_000)} MB`;
}

function yieldToBrowser() {
  return new Promise((resolve) => requestAnimationFrame(resolve));
}

function drawCityFrame(now) {
  requestAnimationFrame(drawCityFrame);
  if (!cityRenderer) return;
  const { gl, program } = cityRenderer;
  const pixelRatio = Math.min(window.devicePixelRatio || 1, 2);
  const width = Math.max(1, Math.floor(cityCanvas.clientWidth * pixelRatio));
  const height = Math.max(1, Math.floor(cityCanvas.clientHeight * pixelRatio));
  if (cityCanvas.width !== width || cityCanvas.height !== height) {
    cityCanvas.width = width;
    cityCanvas.height = height;
  }
  gl.viewport(0, 0, width, height);
  gl.clearColor(0.055, 0.105, 0.086, 1);
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

  if (cityMeshInfo && cityRenderer.vertexCount) {
    const bounds = cityMeshInfo.bounds;
    const center = [
      (bounds.minX + bounds.maxX) / 2,
      (bounds.minY + bounds.maxY) / 2,
      (bounds.minZ + bounds.maxZ) / 2,
    ];
    const span = Math.max(bounds.maxX - bounds.minX, bounds.maxY - bounds.minY, 0.01);
    const projection = perspectiveMatrix(Math.PI / 3.5, width / height, 0.1, 40);
    const view = lookAtMatrix([0, 0, cityRenderer.zoom], [0, 0, 0], [0, 1, 0]);
    const rotation = multiplyMatrix(
      rotationYMatrix(cityRenderer.rotationY),
      rotationXMatrix(cityRenderer.rotationX),
    );
    const modelView = multiplyMatrix(view, rotation);

    gl.useProgram(program);
    gl.bindBuffer(gl.ARRAY_BUFFER, cityRenderer.positionBuffer);
    gl.enableVertexAttribArray(cityRenderer.attributes.position);
    gl.vertexAttribPointer(cityRenderer.attributes.position, 3, gl.FLOAT, false, 0, 0);
    gl.bindBuffer(gl.ARRAY_BUFFER, cityRenderer.normalBuffer);
    gl.enableVertexAttribArray(cityRenderer.attributes.normal);
    gl.vertexAttribPointer(cityRenderer.attributes.normal, 3, gl.FLOAT, false, 0, 0);
    gl.uniformMatrix4fv(cityRenderer.uniforms.projection, false, projection);
    gl.uniformMatrix4fv(cityRenderer.uniforms.modelView, false, modelView);
    gl.uniform3fv(cityRenderer.uniforms.center, center);
    gl.uniform1f(cityRenderer.uniforms.scale, 2.4 / span);
    gl.uniform1f(cityRenderer.uniforms.verticalScale, 2.2);
    gl.uniform2f(cityRenderer.uniforms.heightBounds, bounds.minZ, bounds.maxZ);
    gl.uniform1f(cityRenderer.uniforms.load, cityPlaybackLoad);
    gl.drawArrays(gl.TRIANGLES, 0, cityRenderer.vertexCount);
  }

  cityRenderer.frameCount += 1;
  if (now - cityRenderer.lastFpsTime >= 1000) {
    document.querySelector("#city-model-fps").textContent =
      `FPS ${Math.round((cityRenderer.frameCount * 1000) / (now - cityRenderer.lastFpsTime))}`;
    cityRenderer.frameCount = 0;
    cityRenderer.lastFpsTime = now;
  }
}

function perspectiveMatrix(fieldOfView, aspect, near, far) {
  const scale = 1 / Math.tan(fieldOfView / 2);
  const range = 1 / (near - far);
  return new Float32Array([
    scale / aspect, 0, 0, 0,
    0, scale, 0, 0,
    0, 0, (far + near) * range, -1,
    0, 0, 2 * far * near * range, 0,
  ]);
}

function lookAtMatrix(eye, center, up) {
  let zx = eye[0] - center[0];
  let zy = eye[1] - center[1];
  let zz = eye[2] - center[2];
  let length = Math.hypot(zx, zy, zz) || 1;
  zx /= length;
  zy /= length;
  zz /= length;
  let xx = up[1] * zz - up[2] * zy;
  let xy = up[2] * zx - up[0] * zz;
  let xz = up[0] * zy - up[1] * zx;
  length = Math.hypot(xx, xy, xz) || 1;
  xx /= length;
  xy /= length;
  xz /= length;
  const yx = zy * xz - zz * xy;
  const yy = zz * xx - zx * xz;
  const yz = zx * xy - zy * xx;
  return new Float32Array([
    xx, yx, zx, 0,
    xy, yy, zy, 0,
    xz, yz, zz, 0,
    -(xx * eye[0] + xy * eye[1] + xz * eye[2]),
    -(yx * eye[0] + yy * eye[1] + yz * eye[2]),
    -(zx * eye[0] + zy * eye[1] + zz * eye[2]),
    1,
  ]);
}

function rotationXMatrix(angle) {
  const cosine = Math.cos(angle);
  const sine = Math.sin(angle);
  return new Float32Array([
    1, 0, 0, 0,
    0, cosine, sine, 0,
    0, -sine, cosine, 0,
    0, 0, 0, 1,
  ]);
}

function rotationYMatrix(angle) {
  const cosine = Math.cos(angle);
  const sine = Math.sin(angle);
  return new Float32Array([
    cosine, 0, -sine, 0,
    0, 1, 0, 0,
    sine, 0, cosine, 0,
    0, 0, 0, 1,
  ]);
}

function multiplyMatrix(a, b) {
  const result = new Float32Array(16);
  for (let column = 0; column < 4; column += 1) {
    for (let row = 0; row < 4; row += 1) {
      result[column * 4 + row] =
        a[row] * b[column * 4]
        + a[4 + row] * b[column * 4 + 1]
        + a[8 + row] * b[column * 4 + 2]
        + a[12 + row] * b[column * 4 + 3];
    }
  }
  return result;
}

function resetCityPlayback(result) {
  pauseCityPlayback();
  cityPlaybackResult = result;
  const baseSeries = result.baseline.series || [];
  const frameCount = Math.max(baseSeries.length, result.alternative?.series?.length || 0);
  if (!frameCount) {
    cityPlaybackState.textContent = "Không có chuỗi thời gian";
    document.querySelector("#city-playback-note").textContent =
      "API không trả về chuỗi kết quả để phát lại.";
    return;
  }
  const lastIndex = frameCount - 1;
  cityPlaybackTime.min = "0";
  cityPlaybackTime.max = String(lastIndex);
  cityPlaybackTime.value = "0";
  cityPlaybackTime.disabled = false;
  cityPlaybackToggle.disabled = frameCount < 2;
  document.querySelector("#city-playback-note").textContent =
    `Đã nhận chuỗi kết quả từ server (${frameCount} mốc). Màu 3D thay đổi tương đối theo PCU toàn mạng, không phải bản đồ ùn tắc theo vị trí.`;
  setCityPlaybackFrame(0);
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    cityPlaybackState.textContent = "Sẵn sàng · chuyển động giảm";
  } else {
    startCityPlayback();
  }
}

function setCityPlaybackFrame(index) {
  if (!cityPlaybackResult) return;
  const baseline = cityPlaybackResult.baseline.series || [];
  const alternative = cityPlaybackResult.alternative?.series || [];
  const flood = cityPlaybackResult.flood_lite.series || [];
  const lastIndex = Math.max(baseline.length, alternative.length) - 1;
  cityPlaybackIndex = Math.max(0, Math.min(lastIndex, index));
  cityPlaybackTime.value = String(cityPlaybackIndex);

  const baselineFrame = baseline[cityPlaybackIndex] || baseline.at(-1);
  const alternativeFrame = alternative[cityPlaybackIndex] || alternative.at(-1);
  const floodFrame = flood[cityPlaybackIndex] || flood.at(-1);
  const maxVehicles = Math.max(
    1,
    ...baseline.map((frame) => frame.vehicles_in_network),
    ...alternative.map((frame) => frame.vehicles_in_network),
  );
  const currentVehicles = baselineFrame?.vehicles_in_network || 0;
  cityPlaybackLoad = Math.max(0, Math.min(1, currentVehicles / maxVehicles));
  document.querySelector("#city-playback-vehicles").textContent =
    `${numberFormatter.format(currentVehicles)} PCU`;
  document.querySelector("#city-playback-alternative").textContent =
    `${numberFormatter.format(alternativeFrame?.vehicles_in_network || 0)} PCU`;
  const maxDepth = Math.max(0, ...(floodFrame?.depths_m || [0]));
  document.querySelector("#city-playback-depth").textContent = `${depthFormatter.format(maxDepth)} m`;
  const minute = baselineFrame?.minute ?? alternativeFrame?.minute ?? cityPlaybackIndex;
  const finalMinute = baseline.at(-1)?.minute ?? alternative.at(-1)?.minute ?? lastIndex;
  document.querySelector("#city-playback-minute").textContent = `${minute} / ${finalMinute} phút`;
  updateCityLoadChip();
}

function startCityPlayback() {
  if (!cityPlaybackResult || cityPlaybackTimer || cityPlaybackTime.disabled) return;
  const lastIndex = Number(cityPlaybackTime.max);
  if (cityPlaybackIndex >= lastIndex) setCityPlaybackFrame(0);
  cityPlaybackState.textContent = "Đang phát lại";
  cityPlaybackState.classList.add("is-playing");
  cityPlaybackToggle.textContent = "Ⅱ Tạm dừng";
  cityPlaybackToggle.setAttribute("aria-label", "Tạm dừng phát lại mô phỏng");
  cityPlaybackTimer = window.setInterval(() => {
    if (cityPlaybackIndex >= lastIndex) {
      pauseCityPlayback();
      cityPlaybackState.textContent = "Đã phát hết";
      return;
    }
    setCityPlaybackFrame(cityPlaybackIndex + 1);
  }, 650);
}

function pauseCityPlayback() {
  if (cityPlaybackTimer) window.clearInterval(cityPlaybackTimer);
  cityPlaybackTimer = null;
  cityPlaybackToggle.textContent = "▶ Phát lại";
  cityPlaybackToggle.setAttribute("aria-label", "Phát lại mô phỏng");
  cityPlaybackState.classList.remove("is-playing");
  if (cityPlaybackResult && cityPlaybackState.textContent === "Đang phát lại") {
    cityPlaybackState.textContent = "Tạm dừng";
  }
}

function updateCityLoadChip() {
  const chip = document.querySelector("#city-model-load-chip");
  if (!cityMeshInfo || !cityPlaybackResult) {
    chip.hidden = true;
    return;
  }
  const frame = cityPlaybackResult.baseline.series?.[cityPlaybackIndex];
  chip.textContent = `Tải toàn mạng · ${numberFormatter.format(frame?.vehicles_in_network || 0)} PCU`;
  chip.hidden = false;
}

function deltaText(base, alternative) {
  if (Math.abs(base) < 1e-9) return "Phương án: 0";
  const percent = ((alternative - base) / base) * 100;
  return `${formatSigned(percent)}% so với cơ sở`;
}

function formatSigned(value) {
  const rounded = numberFormatter.format(Math.abs(value));
  if (Math.abs(value) < 0.05) return "0";
  return `${value > 0 ? "+" : "−"}${rounded}`;
}

async function checkHealth() {
  const label = document.querySelector("#service-status");
  const indicator = document.querySelector("#service-indicator");
  try {
    const response = await fetch("/api/v1/health");
    if (!response.ok) throw new Error("health check failed");
    label.textContent = "API và mô phỏng sẵn sàng";
    indicator.classList.remove("is-checking", "is-offline");
    indicator.classList.add("is-online");
  } catch {
    label.textContent = "Không kết nối được API";
    indicator.classList.remove("is-checking", "is-online");
    indicator.classList.add("is-offline");
  }
}

window.addEventListener("resize", () => {
  if (lastResult) {
    drawTrafficChart(
      lastResult.baseline.series,
      lastResult.alternative?.series || null,
    );
    drawWaterChart(lastResult.flood_lite.series);
  }
});

initializeCityViewer();
checkHealth();
