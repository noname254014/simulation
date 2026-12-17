import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { HanoiCityViewer } from "./components/HanoiCityViewer";
import "./styles.css";

/** Standalone entry (no login, no API): serves the replay files in public/city. */
const rootElement = document.getElementById("root");
if (!rootElement) throw new Error("Missing root element.");

createRoot(rootElement).render(
  <StrictMode>
    <HanoiCityViewer standalone />
  </StrictMode>,
);
