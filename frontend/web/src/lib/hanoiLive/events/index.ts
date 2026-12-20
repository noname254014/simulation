/** Scenario engine entry point: importing this module registers the built-in events. */
import "./builtin";
export * from "./registry";
export * from "./results";
export * from "./scenario";
export * from "./state";
export * from "./types";
export { PRESETS, presetById } from "./presets";
export { edge } from "./builtin";
