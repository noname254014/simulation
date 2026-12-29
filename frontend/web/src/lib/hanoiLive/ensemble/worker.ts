/** Web Worker: runs ensemble members one at a time, off the thread that draws the city. */
import { createHandler } from "./handler";
import type { FromWorker, ToWorker } from "./protocol";

const port = self as unknown as { postMessage(m: FromWorker, transfer?: ArrayBuffer[]): void; onmessage: ((e: MessageEvent<ToWorker>) => void) | null };
const handle = createHandler((m, transfer) => port.postMessage(m, transfer ?? []));
port.onmessage = (e) => handle(e.data);
