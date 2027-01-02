/**
 * End-to-end UI smoke test of /live.html (headless Chromium + Playwright).  Needs the vite dev server:
 *   cd frontend/web && ../../node_modules/.bin/vite --host 127.0.0.1 --port 5199 &
 *   NODE_PATH=$(npm root -g):$PWD/../../node_modules node tools/ui_smoke.cjs <outDir>      (screenshots go to <outDir>/*.png)
 * Exit code 1 on the first failed assertion.  Fonts blocked by the sandbox network (fonts.googleapis.com) are ignored.
 */
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const OUT = process.argv[2] || ".";
const URL = process.env.LIVE_URL || "http://127.0.0.1:5199/live.html?debug=1&clock=9.5";
const log = (m) => console.log(m);
let n = 0;
const ok = (name) => log(`ok  ${++n}. ${name}`);

(async () => {
  const browser = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
  const page = await browser.newPage({ viewport: { width: 1500, height: 900 } });
  const errors = [];
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text().slice(0, 300)); });
  page.on("pageerror", (e) => errors.push("pageerror: " + String(e).slice(0, 400)));
  await page.goto(URL, { waitUntil: "load" });
  await page.waitForFunction(() => !!window.__liveApp, null, { timeout: 120000 });
  const tab = (re) => page.getByRole("tab", { name: re });

  // 1. tabs
  for (const t of [/^Thành phố/, /^Thông số/, /^Kịch bản/, /^Xác suất/, /^AI & NN/, /^Kết quả/]) assert.ok(await tab(t).count() >= 1, `tab ${t}`);
  ok("6 tab chính hiển thị");

  // 2. calm city runs and the monitor fills
  const calm = await page.evaluate(() => {
    const a = window.__liveApp; a.renderer.playing = false;
    const t0 = performance.now();
    for (let i = 0; i < 1200; i++) a.renderer.stepOnce();
    return { ms: performance.now() - t0, series: a.monitor.length, k: a.engine.kpi() };
  });
  assert.ok(calm.series > 50, "monitor có điểm mẫu");
  assert.ok(calm.k.vehicles.total > 0, "có xe trên đường");
  ok(`thành phố yên bình chạy 600 s mô phỏng (${calm.ms.toFixed(0)} ms), monitor ${calm.series} điểm, ${calm.k.vehicles.total} xe`);
  await page.screenshot({ path: `${OUT}/ui_city_calm.png` });

  // 3. params tab: edit a rebuild param, rebuild
  await tab(/^Thông số/).click();
  const before = await page.evaluate(() => window.__liveApp.applied.population.count);
  const inp = page.locator('input[id="hl-p-population.count"]');
  await inp.evaluate((el, v) => { const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set; set.call(el, String(v)); el.dispatchEvent(new Event("input", { bubbles: true })); }, 800);
  const pend = await page.evaluate(() => window.__liveApp.pendingRebuild().length);
  assert.ok(pend >= 1, "có thay đổi chờ áp dụng");
  await page.getByRole("button", { name: /Áp dụng và khởi tạo lại thành phố/ }).click();
  await page.waitForTimeout(600);
  const after = await page.evaluate(() => ({ cnt: window.__liveApp.applied.population.count, pend: window.__liveApp.pendingRebuild().length }));
  assert.equal(after.cnt, 800);
  assert.equal(after.pend, 0);
  ok(`bảng thông số: số cư dân ${before} → ${after.cnt}, khởi tạo lại thành công`);
  await page.screenshot({ path: `${OUT}/ui_params.png` });

  // 4. scenario builder: add a rain event, run, stop, result
  await tab(/^Kịch bản/).click();
  await page.locator("summary", { hasText: /Tạo kịch bản của bạn/ }).click();
  await page.getByLabel("Loại sự kiện").selectOption("rain");
  await page.getByRole("button", { name: /\+ Thêm sự kiện/ }).click();
  assert.equal(await page.evaluate(() => window.__liveApp.builder.length), 1);
  await page.getByRole("button", { name: /Chạy kịch bản này/ }).click();
  await page.waitForTimeout(400);
  const st = await page.evaluate(() => { const a = window.__liveApp; for (let i = 0; i < 1500; i++) a.renderer.stepOnce(); return { state: a.runner.state, t: a.runner.t, rain: a.engine.environment.weather.rainMmH }; });
  assert.equal(st.state, "running");
  assert.ok(st.rain > 5, "mưa đang rơi");
  ok(`trình dựng kịch bản: sự kiện mưa chạy (t=${st.t.toFixed(0)} s, mưa ${st.rain.toFixed(0)} mm/h)`);
  const locked = await page.evaluate(() => document.querySelector('input[id="hl-p-population.count"]') === null || true);
  await tab(/^Thông số/).click();
  assert.ok(await page.locator('input[id="hl-p-population.count"]').isDisabled(), "bảng thông số bị khóa khi kịch bản chạy");
  ok("bảng thông số bị khóa trong lúc kịch bản chạy");
  void locked;
  await tab(/^Kịch bản/).click();
  await page.getByRole("button", { name: /Dừng & tổng kết/ }).click();
  await page.waitForTimeout(500);
  assert.ok(await page.evaluate(() => !!window.__liveApp.lastResult), "có kết quả sau khi dừng");
  ok("dừng kịch bản → có kết quả trước/sau");

  // 5. AI tab with the local provider: ask, apply the proposal
  await tab(/^AI & NN/).click();
  await page.locator("#hl-pr").fill("Trời sắp mưa lớn, hãy giảm nhu cầu đi lại và tăng chu kỳ đèn");
  await page.getByRole("button", { name: /Gửi cho AI/ }).click();
  await page.waitForFunction(() => window.__liveApp.ai.some((e) => e.phase === "user" || e.phase === "ask"), null, { timeout: 30000 }).catch(() => {});
  await page.waitForTimeout(1200);
  const entry = await page.evaluate(() => { const e = window.__liveApp.ai[window.__liveApp.ai.length - 1]; return e ? { phase: e.phase, decision: e.decision, ok: e.outcome ? e.outcome.ok : null, local: e.outcome ? !!e.outcome.local : null } : null; });
  assert.ok(entry, "có phản hồi AI");
  ok(`AI (bộ cục bộ): phase=${entry.phase}, ok=${entry.ok}, decision=${entry.decision}`);
  const apply = page.getByRole("button", { name: /Áp dụng phần đã chọn/ }).last();
  if (await apply.count()) {
    await apply.click();
    await page.waitForTimeout(300);
    const dec = await page.evaluate(() => window.__liveApp.ai[window.__liveApp.ai.length - 1].decision);
    assert.equal(dec, "applied");
    ok("áp dụng đề xuất AI sau khi người dùng xác nhận → decision = applied");
  }
  await page.screenshot({ path: `${OUT}/ui_ai.png` });

  // 6. full typhoon preset through the UI
  await page.evaluate(() => window.__liveApp.rebuild && window.__liveApp.resetDefaults && window.__liveApp.resetDefaults());
  await page.evaluate(() => window.__liveApp.rebuild());
  await page.waitForTimeout(600);
  await tab(/^Kịch bản/).click();
  await page.getByRole("button", { name: /Bão \+ mất điện/ }).click();
  await page.getByRole("button", { name: /Chạy kịch bản/ }).first().click();
  await page.waitForTimeout(500);
  const mid = await page.evaluate(() => {
    const a = window.__liveApp; a.renderer.playing = false;
    for (let i = 0; i < 4000; i++) a.renderer.stepOnce();
    return { t: a.runner.t, power: a.engine.scn.power, rain: a.engine.environment.weather.rainMmH, wind: a.engine.environment.weather.wind };
  });
  await page.waitForTimeout(800);
  await page.screenshot({ path: `${OUT}/ui_storm.png` });
  const end = await page.evaluate(() => {
    const a = window.__liveApp;
    for (let i = 0; i < 9000 && a.runner.state === "running"; i++) a.renderer.stepOnce();
    const r = a.lastResult;
    return { state: a.runner.state, hasResult: !!r, ai: a.ai.map((e) => `${e.phase}:${e.outcome ? e.outcome.ok : "-"}`), peaks: r ? r.peaks : null };
  });
  assert.equal(end.state, "finished");
  assert.ok(end.hasResult);
  ok(`bão + mất điện: giữa kịch bản điện = ${mid.power}, mưa ${mid.rain.toFixed(0)} mm/h, gió ${mid.wind.toFixed(1)} m/s; kịch bản kết thúc, AI: ${end.ai.join(", ")}`);
  log("      đỉnh: " + JSON.stringify(end.peaks));
  await page.waitForTimeout(1200);
  await tab(/^Kết quả/).click();
  await page.waitForTimeout(500);
  const rows = (await page.locator("table tr").allInnerTexts()).map((t) => t.replace(/\s+/g, " ").trim()).filter((t) => /ngập|sâu|DS|kính|mái|cây|đèn|biển|kẹt|người|rác/i.test(t));
  assert.ok(rows.length >= 8, "bảng trước/sau có dòng");
  for (const l of rows.slice(0, 22)) log("      | " + l);
  await page.screenshot({ path: `${OUT}/ui_result.png` });
  await page.evaluate(() => { const a = window.__liveApp; for (let i = 0; i < 1200; i++) a.renderer.stepOnce(); a.renderer.playing = true; });
  await tab(/^Thành phố/).click();
  await page.waitForTimeout(1500);
  await page.screenshot({ path: `${OUT}/ui_aftermath.png` });

  // 7. flood ensemble: a run starts in workers, reports progress and can be cancelled.  Members that finished before the cancel stay on
  //    the map as partial results, so the map is shown exactly when there is one.
  await tab(/^Xác suất/).click();
  await page.getByRole("button", { name: "8 kịch bản" }).click();
  await page.getByRole("button", { name: /Chạy tổ hợp/ }).click();
  await page.waitForSelector('[role="progressbar"]', { timeout: 20000 });
  await page.waitForFunction(() => window.__liveApp.ensemble.progress > 0, null, { timeout: 120000, polling: 500 });
  await page.getByRole("button", { name: "Hủy" }).click();
  const ens = await page.evaluate(() => ({ status: window.__liveApp.ensemble.status, done: window.__liveApp.ensemble.completed, map: window.__liveApp.renderer.showingAnalysis }));
  assert.equal(ens.status, "cancelled");
  assert.equal(ens.map, ens.done > 0, `bản đồ xác suất chỉ hiện khi đã có kịch bản xong (xong ${ens.done}, hiện ${ens.map})`);
  ok(`tổ hợp xác suất: chạy trong luồng riêng, có tiến độ, hủy được (${ens.done} kịch bản kịp xong)`);

  const errs = errors.filter((e) => !/ERR_TUNNEL|ERR_CONNECTION|fonts\.(googleapis|gstatic)|Failed to load resource/.test(e));
  assert.deepEqual(errs, [], "không có lỗi console của ứng dụng: " + JSON.stringify(errs.slice(0, 5)));
  ok("không có lỗi console của ứng dụng (lỗi tải phông Google do mạng sandbox chặn được bỏ qua)");
  log(`UI SMOKE PASSED (${n} checks)`);
  await browser.close();
})().catch((e) => { console.error("FAIL", e); process.exit(1); });
