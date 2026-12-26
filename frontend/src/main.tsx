import { createRoot } from "react-dom/client";
import App from "./App";
import "./styles.css";

const container = document.getElementById("root");
if (!container) {
  throw new Error("Root element not found");
}

createRoot(container).render(<App />);
(window as Window & { __AAPDA_BOOTED__?: boolean }).__AAPDA_BOOTED__ = true;
try {
  window.sessionStorage.removeItem("aapda_boot_reload");
} catch {
  // storage may be blocked
}
