import { app } from "../../scripts/app.js";

app.registerExtension({
  name: "H3Director.Workbench",
  async setup() {
    const button = document.createElement("button");
    button.textContent = "🎬 H3 Director";
    button.title = "Open the end-to-end H3 Director workbench";
    button.style.cssText = "position:fixed;right:18px;top:64px;z-index:10000;padding:9px 14px;border:1px solid #7455ff;border-radius:8px;background:#1c1730;color:#fff;font-weight:700;cursor:pointer;box-shadow:0 4px 16px #0008";
    button.onclick = () => window.open("/h3d/workbench", "_blank");
    document.body.appendChild(button);
  },
});
