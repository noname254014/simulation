import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { HanoiLiveViewer } from "./components/HanoiLiveViewer";
import "./fonts";
import "./styles.css";

/** Standalone entry of the living city (no login, no API): serves city.json / orchestrator_weights.json from public/city. */
const rootElement = document.getElementById("root");
if (!rootElement) throw new Error("Missing root element.");

createRoot(rootElement).render(
  <StrictMode>
    <HanoiLiveViewer standalone />
  </StrictMode>,
);
