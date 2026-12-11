import { readFileSync, rmSync } from "node:fs";
import { join } from "node:path";

// DSH: Chrome is started without piped stdio inside the DSH sandbox, so the
// DevTools port is read from the profile Chrome writes before it is ready.
function publishedPort(profile) {
  try {
    const [port] = readFileSync(join(profile, "DevToolsActivePort"), "utf8").split("\n");
    const value = Number(port);
    return Number.isInteger(value) && value > 0 ? value : undefined;
  } catch {
    return undefined;
  }
}

export async function chromePort(chrome, profile) {
  try {
    return await new Promise((done, fail) => {
      let text = "";
      let settled = false;
      const clean = () => {
        clearTimeout(timer);
        clearInterval(poll);
        chrome.stderr?.off("data", data);
        chrome.off("error", error);
        chrome.off("exit", exited);
      };
      const finish = (settle) => {
        if (settled) return;
        settled = true;
        clean();
        settle();
      };
      const error = (cause) => finish(() => fail(cause));
      const exited = (code, signal) => error(new Error(`Chrome exited before startup: ${code ?? signal}`));
      const data = (chunk) => {
        text += chunk;
        const match = text.match(/DevTools listening on ws:\/\/[^:]+:(\d+)\//);
        if (match) finish(() => done(Number(match[1])));
      };
      const timer = setTimeout(() => error(new Error("Chrome did not start")), 20000);
      const poll = setInterval(() => {
        const port = publishedPort(profile);
        if (port !== undefined) finish(() => done(port));
      }, 100);
      chrome.stderr?.on("data", data);
      chrome.on("error", error);
      chrome.on("exit", exited);
    });
  } catch (error) {
    chrome.kill("SIGKILL");
    rmSync(profile, { recursive: true, force: true });
    throw error;
  }
}
