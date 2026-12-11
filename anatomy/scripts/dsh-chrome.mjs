/**
 * DSH: launch headless Chrome on a host whose sandbox forbids piped child stdio
 * and refuses Chrome's own sandbox (both true for the DSH Windows sandbox).
 *
 * Chrome then publishes its DevTools port in <profile>/DevToolsActivePort, which
 * chrome-port.mjs reads instead of parsing stderr.
 *
 * ANATOMY_CHROME_PIPES=1     keep piped stdio (a normal Windows host)
 * ANATOMY_CHROME_SANDBOX=1   keep Chrome's own sandbox (a normal Windows host)
 */
import { spawn } from "node:child_process";

export const NO_PIPES = process.platform === "win32" && process.env.ANATOMY_CHROME_PIPES !== "1";

export const NO_CHROME_SANDBOX = process.platform === "win32" && process.env.ANATOMY_CHROME_SANDBOX !== "1";

export function chromeFlags() {
  return NO_CHROME_SANDBOX ? ["--no-sandbox"] : [];
}

export function startChrome(binary, args) {
  return spawn(binary, args, NO_PIPES ? { stdio: "ignore", windowsHide: true } : {});
}
